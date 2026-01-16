"""
Storage Agent Module
Agent 3: Finds unique HR entries and stores them in Supabase database.
"""

import os
import json
import httpx
from typing import Dict, List, Any, Optional, Set, Tuple
from datetime import datetime

from agents.base_agent import BaseAgent, AgentResponse


class StorageAgent(BaseAgent):
    """
    Agent 3: Storage Agent
    
    Responsibilities:
    - Analyzes all parsed HR records from uploaded files
    - Uses AI to identify truly unique entries (deduplication)
    - Stores unique entries in Supabase database
    - Returns summary of stored entries
    """
    
    def __init__(
        self, 
        api_key: Optional[str] = None, 
        model: str = "gpt-4o",
        supabase_url: Optional[str] = None,
        supabase_key: Optional[str] = None
    ):
        """
        Initialize the Storage Agent.
        
        Args:
            api_key: OpenAI API key
            model: OpenAI model to use
            supabase_url: Supabase project URL
            supabase_key: Supabase API key (anon or service role)
        """
        super().__init__(api_key=api_key, model=model, temperature=0.1, max_tokens=4000)
        self._name = "Storage Agent"
        self._description = "Finds unique HR entries and stores them in Supabase"
        
        # Supabase configuration
        self.supabase_url = supabase_url or os.getenv('SUPABASE_URL')
        self.supabase_key = supabase_key or os.getenv('SUPABASE_KEY')
        
        if not self.supabase_url or not self.supabase_key:
            print("Warning: Supabase credentials not configured")
    
    @property
    def name(self) -> str:
        return self._name
    
    @property
    def description(self) -> str:
        return self._description
    
    @property
    def system_prompt(self) -> str:
        """Return the system prompt for this agent."""
        return """You are a data deduplication expert specializing in HR contact records.
Your task is to identify truly unique entries from HR contact databases and help store them efficiently.
You analyze records considering variations in spelling, formatting, and data quality issues.
Focus on identifying duplicate contacts while preserving all genuinely unique entries."""
    
    def execute(
        self, 
        parsed_files: List[Any],
        plagiarism_report: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """
        Execute the storage agent workflow.
        
        Args:
            parsed_files: List of ParsedFile objects with HR records
            plagiarism_report: Optional plagiarism detection results
            
        Returns:
            AgentResponse with storage results
        """
        try:
            # Step 1: Extract all records from parsed files
            all_records = self._extract_all_records(parsed_files)
            
            if not all_records:
                return AgentResponse(
                    success=True,
                    data={
                        'message': 'No records to store',
                        'total_records': 0,
                        'unique_records': 0,
                        'stored_records': 0
                    },
                    agent_name=self.name
                )
            
            # Step 2: Use AI to identify unique entries
            unique_records = self._identify_unique_records(all_records, plagiarism_report)
            
            # Step 3: Store unique records in Supabase
            storage_result = self._store_in_supabase(unique_records)
            
            return AgentResponse(
                success=True,
                data={
                    'message': 'Successfully processed and stored unique entries',
                    'total_records': len(all_records),
                    'unique_records': len(unique_records),
                    'stored_records': storage_result['stored_count'],
                    'skipped_duplicates': storage_result['skipped_count'],
                    'errors': storage_result['errors'],
                    'stored_entries': storage_result['stored_entries'][:10]  # First 10 for display
                },
                agent_name=self.name
            )
            
        except Exception as e:
            return AgentResponse(
                success=False,
                error=f"Storage agent error: {str(e)}",
                agent_name=self.name
            )
    
    def _extract_all_records(self, parsed_files: List[Any]) -> List[Dict[str, Any]]:
        """Extract all HR records from parsed files into a flat list."""
        all_records = []
        
        for pf in parsed_files:
            for record in pf.records:
                record_dict = record.to_dict() if hasattr(record, 'to_dict') else record
                record_dict['source_file'] = pf.filename
                all_records.append(record_dict)
        
        return all_records
    
    def _identify_unique_records(
        self, 
        all_records: List[Dict[str, Any]],
        plagiarism_report: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Use AI to identify truly unique records.
        
        The AI considers:
        - Exact duplicates (same email, phone, name)
        - Near-duplicates (similar names, same company)
        - Plagiarism report to understand which entries are duplicated
        """
        # First, do a basic deduplication by key fields
        seen_keys: Set[Tuple] = set()
        candidate_records = []
        
        for record in all_records:
            # Create a unique key based on email and phone (primary identifiers)
            email = self._normalize_string(record.get('email', ''))
            phone = self._normalize_phone(record.get('phone', ''))
            hr_name = self._normalize_string(record.get('hr_name', ''))
            
            # Skip records without any identifying information
            if not email and not phone and not hr_name:
                continue
            
            # Create composite key
            key = (email.lower() if email else '', phone, hr_name.lower() if hr_name else '')
            
            if key not in seen_keys:
                seen_keys.add(key)
                candidate_records.append(record)
        
        # If we have plagiarism report, use AI to further refine
        if plagiarism_report and self.client and len(candidate_records) <= 100:
            return self._ai_deduplication(candidate_records, plagiarism_report)
        
        return candidate_records
    
    def _ai_deduplication(
        self, 
        records: List[Dict[str, Any]], 
        plagiarism_report: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Use AI to perform intelligent deduplication."""
        
        # Prepare records summary for AI
        records_summary = []
        for i, r in enumerate(records):
            records_summary.append({
                'index': i,
                'company': r.get('company_name', ''),
                'name': r.get('hr_name', ''),
                'email': r.get('email', ''),
                'phone': r.get('phone', ''),
                'location': r.get('location', '')
            })
        
        prompt = f"""You are a data deduplication expert. Analyze these HR contact records and identify which ones are truly unique.

RECORDS TO ANALYZE:
{json.dumps(records_summary, indent=2)}

PLAGIARISM ANALYSIS SUMMARY:
- Total matches found: {plagiarism_report.get('total_matches', 0)}
- Files analyzed: {plagiarism_report.get('total_files', 0)}

TASK:
1. Identify records that represent the SAME person/contact (duplicates)
2. Consider variations in spelling, formatting, partial matches
3. Return the indices of records that should be KEPT (unique entries)

Return a JSON object with this structure:
{{
    "unique_indices": [list of indices to keep],
    "reasoning": "brief explanation of deduplication logic"
}}

Keep ALL records that appear to be different contacts. Only exclude clear duplicates."""

        try:
            response = self._call_openai(prompt)
            result = self._parse_json_response(response)
            
            if result and 'unique_indices' in result:
                unique_indices = result['unique_indices']
                return [records[i] for i in unique_indices if i < len(records)]
        except Exception as e:
            print(f"AI deduplication error: {e}")
        
        # Fallback: return all candidates
        return records
    
    def _store_in_supabase(self, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Store unique records in Supabase database."""
        
        if not self.supabase_url or not self.supabase_key:
            return {
                'stored_count': 0,
                'skipped_count': 0,
                'errors': ['Supabase not configured'],
                'stored_entries': []
            }
        
        stored_count = 0
        skipped_count = 0
        errors = []
        stored_entries = []
        
        # Prepare headers for Supabase REST API
        headers = {
            'apikey': self.supabase_key,
            'Authorization': f'Bearer {self.supabase_key}',
            'Content-Type': 'application/json',
            'Prefer': 'return=representation'
        }
        
        # Get existing entries to avoid duplicates
        existing_keys = self._get_existing_keys(headers)
        
        for record in records:
            try:
                # Prepare record for database
                db_record = self._prepare_db_record(record)
                
                # Check if already exists
                record_key = (
                    db_record.get('email', '').lower(),
                    db_record.get('phone', '')
                )
                
                if record_key in existing_keys:
                    skipped_count += 1
                    continue
                
                # Insert into Supabase
                response = httpx.post(
                    f"{self.supabase_url}/rest/v1/hr_contacts",
                    headers=headers,
                    json=db_record,
                    timeout=30.0
                )
                
                if response.status_code in [200, 201]:
                    stored_count += 1
                    stored_entries.append(db_record)
                    existing_keys.add(record_key)
                elif response.status_code == 409:
                    # Duplicate - skip
                    skipped_count += 1
                else:
                    errors.append(f"Failed to store: {response.text[:100]}")
                    
            except Exception as e:
                errors.append(f"Error storing record: {str(e)[:100]}")
        
        return {
            'stored_count': stored_count,
            'skipped_count': skipped_count,
            'errors': errors[:5],  # Limit errors to 5
            'stored_entries': stored_entries
        }
    
    def _get_existing_keys(self, headers: Dict[str, str]) -> Set[Tuple]:
        """Get ALL existing record keys from database to avoid duplicates (paginated)."""
        existing_keys = set()
        offset = 0
        page_size = 1000
        
        try:
            while True:
                response = httpx.get(
                    f"{self.supabase_url}/rest/v1/hr_contacts",
                    headers=headers,
                    params={
                        'select': 'email,phone',
                        'limit': page_size,
                        'offset': offset
                    },
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    existing = response.json()
                    if not existing:
                        break
                    for record in existing:
                        key = (
                            record.get('email', '').lower() if record.get('email') else '',
                            record.get('phone', '') if record.get('phone') else ''
                        )
                        existing_keys.add(key)
                    if len(existing) < page_size:
                        break
                    offset += page_size
                else:
                    break
        except Exception as e:
            print(f"Error fetching existing records: {e}")
        
        return existing_keys
    
    def _prepare_db_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare a record for database insertion."""
        return {
            'company_name': self._clean_string(record.get('company_name', '')),
            'location': self._clean_string(record.get('location', '')),
            'hr_name': self._clean_string(record.get('hr_name', '')),
            'designation': self._clean_string(record.get('designation', '')),
            'email': self._clean_string(record.get('email', '')).lower(),
            'phone': self._normalize_phone(record.get('phone', '')),
            'linkedin_url': self._clean_string(record.get('linkedin_url', '')),
            'source_file': record.get('source_file', ''),
            'created_at': datetime.now().isoformat()
        }
    
    def _normalize_string(self, value: Any) -> str:
        """Normalize a string value."""
        if value is None:
            return ''
        return str(value).strip()
    
    def _clean_string(self, value: Any) -> str:
        """Clean and normalize a string value."""
        if value is None:
            return ''
        return str(value).strip()[:500]  # Limit length
    
    def _normalize_phone(self, phone: Any) -> str:
        """Normalize phone number for comparison."""
        if phone is None:
            return ''
        # Remove all non-digits
        digits = ''.join(filter(str.isdigit, str(phone)))
        # Take last 10 digits (standard format)
        if len(digits) > 10:
            digits = digits[-10:]
        return digits
    
    def get_stored_count(self) -> int:
        """Get the total count of stored records in the database."""
        if not self.supabase_url or not self.supabase_key:
            return 0
        
        headers = {
            'apikey': self.supabase_key,
            'Authorization': f'Bearer {self.supabase_key}',
            'Content-Type': 'application/json',
            'Prefer': 'count=exact'
        }
        
        try:
            response = httpx.head(
                f"{self.supabase_url}/rest/v1/hr_contacts",
                headers=headers,
                params={'select': '*'},
                timeout=10.0
            )
            
            if response.status_code == 200:
                count = response.headers.get('content-range', '').split('/')[-1]
                return int(count) if count.isdigit() else 0
        except Exception:
            pass
        
        return 0
    
    def get_all_records(self) -> List[Dict[str, Any]]:
        """Get ALL records from the database (paginated fetch)."""
        if not self.supabase_url or not self.supabase_key:
            return []
        
        headers = {
            'apikey': self.supabase_key,
            'Authorization': f'Bearer {self.supabase_key}',
            'Content-Type': 'application/json'
        }
        
        all_records = []
        offset = 0
        page_size = 1000
        
        try:
            while True:
                response = httpx.get(
                    f"{self.supabase_url}/rest/v1/hr_contacts",
                    headers=headers,
                    params={
                        'select': '*',
                        'order': 'created_at.desc',
                        'limit': page_size,
                        'offset': offset
                    },
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    records = response.json()
                    if not records:
                        break
                    all_records.extend(records)
                    if len(records) < page_size:
                        break
                    offset += page_size
                else:
                    break
        except Exception as e:
            print(f"Error fetching records: {e}")
        
        return all_records
