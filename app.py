"""
HR Plagiarism Checker - Flask Application
Main application factory and routes.

Uses a multi-agent architecture:
- Agent 1: PlagiarismAnalysisAgent - Analyzes detection results
- Agent 2: ReportGeneratorAgent - Generates comprehensive reports
- Agent 3: StorageAgent - Stores unique entries in database
- Agent 4: ScriptGeneratorAgent - Generates personalized calling scripts
- Agent 5: CallAnalysisAgent - Analyzes call recordings for feedback
"""

import os
import uuid
import shutil
from datetime import datetime
from typing import Dict, List, Any

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session
from werkzeug.utils import secure_filename

from config import get_config
from services.file_processor import FileProcessor
from services.plagiarism_detector import PlagiarismDetector
from agents import PlagiarismAnalysisAgent, ReportGeneratorAgent, CallAnalysisAgent, get_all_agents


def create_app(config_class=None):
    """Application factory function."""
    app = Flask(__name__)
    
    # Load configuration
    if config_class is None:
        config_class = get_config()
    app.config.from_object(config_class)
    
    # Ensure upload folder exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Initialize services
    file_processor = FileProcessor(allowed_extensions=app.config['ALLOWED_EXTENSIONS'])
    plagiarism_detector = PlagiarismDetector(
        weights=app.config['PLAGIARISM_WEIGHTS'],
        threshold=app.config['PLAGIARISM_THRESHOLD']
    )
    
    # Initialize AI Agents (Multi-Agent Architecture)
    agents = get_all_agents(
        api_key=app.config['OPENAI_API_KEY'],
        model=app.config['OPENAI_MODEL'],
        supabase_url=app.config.get('SUPABASE_URL'),
        supabase_key=app.config.get('SUPABASE_KEY'),
        assemblyai_key=app.config.get('ASSEMBLYAI_API_KEY')
    )
    
    # Store services and agents in app context
    app.file_processor = file_processor
    app.plagiarism_detector = plagiarism_detector
    app.agents = agents
    app.analysis_agent = agents['plagiarism_analysis']
    app.report_agent = agents['report_generator']
    app.storage_agent = agents['storage']
    app.script_agent = agents['script_generator']
    app.call_analysis_agent = agents['call_analysis']
    
    # Store analysis results in memory (for production, use Redis or database)
    app.analysis_cache: Dict[str, Dict[str, Any]] = {}
    
    def allowed_file(filename: str) -> bool:
        """Check if file extension is allowed."""
        return file_processor.is_allowed_file(filename)
    
    def allowed_audio_file(filename: str) -> bool:
        """Check if audio file extension is allowed."""
        if '.' not in filename:
            return False
        ext = filename.rsplit('.', 1)[1].lower()
        return ext in app.config['ALLOWED_AUDIO_EXTENSIONS']
    
    def cleanup_old_uploads():
        """Clean up old upload directories (older than 1 hour)."""
        upload_folder = app.config['UPLOAD_FOLDER']
        if not os.path.exists(upload_folder):
            return
        
        current_time = datetime.now().timestamp()
        for item in os.listdir(upload_folder):
            item_path = os.path.join(upload_folder, item)
            if os.path.isdir(item_path):
                # Check directory age
                dir_time = os.path.getmtime(item_path)
                if current_time - dir_time > 3600:  # 1 hour
                    try:
                        shutil.rmtree(item_path)
                    except Exception:
                        pass
    
    @app.route('/')
    def index():
        """Home page with file upload form."""
        cleanup_old_uploads()
        return render_template('index.html', 
                             min_files=app.config['MIN_FILES'],
                             max_files=app.config['MAX_FILES'],
                             allowed_extensions=list(app.config['ALLOWED_EXTENSIONS']))
    
    @app.route('/upload', methods=['POST'])
    def upload_files():
        """Handle file uploads and initiate plagiarism check."""
        if 'files[]' not in request.files:
            flash('No files uploaded', 'error')
            return redirect(url_for('index'))
        
        files = request.files.getlist('files[]')
        
        # Validate number of files
        valid_files = [f for f in files if f.filename and allowed_file(f.filename)]
        
        if len(valid_files) < app.config['MIN_FILES']:
            flash(f'Please upload at least {app.config["MIN_FILES"]} valid files', 'error')
            return redirect(url_for('index'))
        
        if len(valid_files) > app.config['MAX_FILES']:
            flash(f'Maximum {app.config["MAX_FILES"]} files allowed', 'error')
            return redirect(url_for('index'))
        
        # Create unique session directory for uploads
        session_id = str(uuid.uuid4())
        session_dir = os.path.join(app.config['UPLOAD_FOLDER'], session_id)
        os.makedirs(session_dir, exist_ok=True)
        
        # Save uploaded files
        file_paths = []
        for file in valid_files:
            filename = secure_filename(file.filename)
            filepath = os.path.join(session_dir, filename)
            file.save(filepath)
            file_paths.append((filepath, filename))
        
        try:
            # Process files
            parsed_files = file_processor.process_multiple_files(file_paths)
            
            # Check for parsing errors
            total_records = sum(len(pf.records) for pf in parsed_files)
            if total_records == 0:
                flash('No valid HR records found in uploaded files. Please check file format.', 'error')
                shutil.rmtree(session_dir, ignore_errors=True)
                return redirect(url_for('index'))
            
            # Detect plagiarism (core detection algorithm)
            report = plagiarism_detector.detect_plagiarism(parsed_files)
            
            # ============================================
            # MULTI-AGENT PIPELINE
            # ============================================
            
            # Agent 1: Plagiarism Analysis Agent
            # Analyzes the detection results to identify patterns and insights
            analysis_response = app.analysis_agent.execute(report)
            
            # Agent 2: Report Generator Agent
            # Takes analysis and generates comprehensive report
            report_response = app.report_agent.execute(report, analysis_response.data)
            
            # Note: Agent 3 (Storage) is now triggered manually via the "Save to Database" button
            
            # ============================================
            
            # Cache results from agents
            app.analysis_cache[session_id] = {
                'report': report,
                'analysis': analysis_response,
                'generated_report': report_response,
                'parsed_files': parsed_files,
                'timestamp': datetime.now().isoformat(),
                'agents_used': [
                    app.analysis_agent.name,
                    app.report_agent.name
                ]
            }
            
            # Store session_id for results page
            session['current_analysis'] = session_id
            
            return redirect(url_for('results', session_id=session_id))
            
        except Exception as e:
            flash(f'Error processing files: {str(e)}', 'error')
            shutil.rmtree(session_dir, ignore_errors=True)
            return redirect(url_for('index'))
    
    @app.route('/results/<session_id>')
    def results(session_id: str):
        """Display plagiarism check results."""
        if session_id not in app.analysis_cache:
            flash('Analysis not found. Please upload files again.', 'error')
            return redirect(url_for('index'))
        
        cached_data = app.analysis_cache[session_id]
        report = cached_data['report']
        analysis_response = cached_data['analysis']
        report_response = cached_data['generated_report']
        parsed_files = cached_data['parsed_files']
        
        # Prepare data for template
        file_stats = []
        for pf in parsed_files:
            file_stats.append({
                'filename': pf.filename,
                'total_rows': pf.total_rows,
                'valid_records': len(pf.records),
                'parsing_errors': len(pf.parsing_errors)
            })
        
        # Get file breakdown and ensure ALL files are included
        file_breakdown = report_response.data.get('file_breakdown', {})
        
        # Add any files not in the breakdown (files with no matches at all)
        for pf in parsed_files:
            if pf.filename not in file_breakdown:
                file_breakdown[pf.filename] = {
                    'status': 'unique',
                    'max_similarity': 0,
                    'relations': [],
                    'details': 'All entries are unique - no matches with other files'
                }
        
        # Get current database count
        db_count = app.storage_agent.get_stored_count()
        
        # Combine agent outputs for template
        combined_analysis = {
            # From Analysis Agent (patterns/insights for internal use)
            'severity': analysis_response.data.get('severity', report.severity),
            'patterns': analysis_response.data.get('patterns', []),
            'insights': analysis_response.data.get('insights', []),
            # From Report Generator Agent (main verdict & display data)
            'verdict': report_response.data.get('verdict', 'ANALYSIS COMPLETE'),
            'confidence': report_response.data.get('confidence', 'N/A'),
            'plagiarism_detected': report_response.data.get('plagiarism_detected', False),
            'overall_match_percentage': report_response.data.get('overall_match_percentage', 0),
            'summary': report_response.data.get('summary', ''),
            'file_breakdown': file_breakdown,
            # Database info
            'db_count': db_count,
            # Agent metadata
            'agents_used': cached_data.get('agents_used', [])
        }
        
        return render_template('results.html',
                             session_id=session_id,
                             report=report.to_dict(),
                             analysis=combined_analysis,
                             file_stats=file_stats,
                             ai_configured=app.analysis_agent.is_configured())
    
    @app.route('/api/export/<session_id>')
    def export_results(session_id: str):
        """Export results as JSON."""
        if session_id not in app.analysis_cache:
            return jsonify({'error': 'Analysis not found'}), 404
        
        cached_data = app.analysis_cache[session_id]
        report = cached_data['report']
        analysis_response = cached_data['analysis']
        report_response = cached_data['generated_report']
        
        export_data = {
            'timestamp': cached_data['timestamp'],
            'agents_used': cached_data.get('agents_used', []),
            'detection_report': report.to_dict(),
            'analysis_agent_output': analysis_response.to_dict(),
            'report_agent_output': report_response.to_dict()
        }
        
        return jsonify(export_data)
    
    @app.route('/api/save-to-database/<session_id>', methods=['POST'])
    def save_to_database(session_id: str):
        """Save unique entries from the analysis to the database."""
        if session_id not in app.analysis_cache:
            return jsonify({'error': 'Analysis not found'}), 404
        
        cached_data = app.analysis_cache[session_id]
        parsed_files = cached_data['parsed_files']
        report = cached_data['report']
        
        # Get count before storage
        count_before = app.storage_agent.get_stored_count()
        
        # Use Agent 3 to store unique entries
        storage_response = app.storage_agent.execute(parsed_files, report.to_dict())
        
        # Get count after storage
        count_after = app.storage_agent.get_stored_count()
        
        if storage_response.success:
            return jsonify({
                'success': True,
                'total_records': storage_response.data.get('total_records', 0),
                'unique_identified': storage_response.data.get('unique_records', 0),
                'newly_added': storage_response.data.get('stored_records', 0),
                'already_existed': storage_response.data.get('skipped_duplicates', 0),
                'total_in_database': count_after,
                'errors': storage_response.data.get('errors', [])
            })
        else:
            return jsonify({
                'success': False,
                'error': storage_response.error
            }), 500
    
    @app.route('/database')
    def view_database():
        """View ALL entries in the database."""
        records = app.storage_agent.get_all_records()
        total_count = len(records)
        
        return render_template('database.html',
                             records=records,
                             total_count=total_count)
    
    @app.route('/api/database')
    def api_database():
        """API endpoint to get ALL database records."""
        records = app.storage_agent.get_all_records()
        
        return jsonify({
            'total_count': len(records),
            'records': records
        })
    
    @app.route('/call-company')
    def call_company():
        """Page for generating personalized calling scripts."""
        records = app.storage_agent.get_all_records()
        return render_template('call_company.html', 
                             records=records,
                             total_count=len(records))
    
    @app.route('/api/generate-script', methods=['POST'])
    def generate_script():
        """API endpoint to generate personalized calling script."""
        data = request.get_json()
        
        if not data or 'company_id' not in data:
            return jsonify({'error': 'Company ID is required'}), 400
        
        company_id = data['company_id']
        
        # Find the company record
        records = app.storage_agent.get_all_records()
        hr_contact = None
        for record in records:
            if record.get('id') == company_id:
                hr_contact = record
                break
        
        if not hr_contact:
            return jsonify({'error': 'Company not found'}), 404
        
        # Use Script Generator Agent
        script_response = app.script_agent.execute(hr_contact, college_short_name="CCET")
        
        if script_response.success:
            return jsonify({
                'success': True,
                'data': script_response.data
            })
        else:
            return jsonify({
                'success': False,
                'error': script_response.error
            }), 500
    
    @app.route('/api/agents')
    def list_agents():
        """List all available agents and their status."""
        agent_info = []
        for key, agent in app.agents.items():
            agent_info.append({
                'id': key,
                'name': agent.name,
                'description': agent.description,
                'configured': agent.is_configured()
            })
        return jsonify({'agents': agent_info})
    
    @app.route('/analyze-call')
    def analyze_call():
        """Page for analyzing call recordings."""
        return render_template('analyze_call.html')
    
    @app.route('/api/analyze-call', methods=['POST'])
    def api_analyze_call():
        """API endpoint to analyze call recordings."""
        if 'audio_file' not in request.files:
            return jsonify({'error': 'No audio file uploaded'}), 400
        
        audio_file = request.files['audio_file']
        
        if not audio_file.filename:
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_audio_file(audio_file.filename):
            allowed_exts = ', '.join(app.config['ALLOWED_AUDIO_EXTENSIONS'])
            return jsonify({'error': f'Invalid file type. Allowed: {allowed_exts}'}), 400
        
        # Create unique session directory
        session_id = str(uuid.uuid4())
        session_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'calls', session_id)
        os.makedirs(session_dir, exist_ok=True)
        
        try:
            # Save the uploaded file
            filename = secure_filename(audio_file.filename)
            filepath = os.path.join(session_dir, filename)
            audio_file.save(filepath)
            
            # Get optional context
            context = request.form.get('context', '')
            
            # Use Call Analysis Agent
            analysis_response = app.call_analysis_agent.execute(filepath, context=context)
            
            # Clean up the uploaded file
            shutil.rmtree(session_dir, ignore_errors=True)
            
            if analysis_response.success:
                return jsonify({
                    'success': True,
                    'data': analysis_response.data
                })
            else:
                return jsonify({
                    'success': False,
                    'error': analysis_response.error
                }), 500
                
        except Exception as e:
            # Clean up on error
            shutil.rmtree(session_dir, ignore_errors=True)
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500
    
    @app.route('/health')
    def health_check():
        """Health check endpoint for deployment."""
        return jsonify({
            'status': 'healthy',
            'agents': {
                'plagiarism_analysis': app.analysis_agent.is_configured(),
                'report_generator': app.report_agent.is_configured(),
                'storage': app.storage_agent.is_configured(),
                'script_generator': app.script_agent.is_configured(),
                'call_analysis': app.call_analysis_agent.is_configured()
            },
            'timestamp': datetime.now().isoformat()
        })
    
    @app.errorhandler(413)
    def too_large(e):
        """Handle file too large error."""
        flash('File too large. Maximum size is 100MB.', 'error')
        return redirect(url_for('index'))
    
    @app.errorhandler(500)
    def internal_error(e):
        """Handle internal server error."""
        return render_template('error.html', error=str(e)), 500
    
    return app


# Create the application instance
app = create_app()


if __name__ == '__main__':
    app.run(debug=True, port=5000)
