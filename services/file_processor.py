"""
File Processing Service
Handles reading and parsing Excel/CSV files containing HR data.
"""

import os
import re
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field


@dataclass
class HRRecord:
    """Data class representing a single HR record."""
    company_name: str = ""
    location: str = ""
    hr_name: str = ""
    designation: str = ""
    email: str = ""
    phone: str = ""
    linkedin_url: str = ""
    source_file: str = ""
    row_number: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            'company_name': self.company_name,
            'location': self.location,
            'hr_name': self.hr_name,
            'designation': self.designation,
            'email': self.email,
            'phone': self.phone,
            'linkedin_url': self.linkedin_url,
            'source_file': self.source_file,
            'row_number': self.row_number
        }


@dataclass
class ParsedFile:
    """Data class representing a parsed file with HR records."""
    filename: str
    records: List[HRRecord] = field(default_factory=list)
    total_rows: int = 0
    parsing_errors: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            'filename': self.filename,
            'records': [r.to_dict() for r in self.records],
            'total_rows': self.total_rows,
            'parsing_errors': self.parsing_errors
        }


class FileProcessor:
    """Service for processing Excel/CSV files containing HR data."""
    
    # Common column name patterns
    COLUMN_PATTERNS = {
        'company_name': [
            r'company', r'organization', r'org', r'firm', r'employer', r'business'
        ],
        'location': [
            r'location', r'city', r'place', r'address', r'region', r'area', r'state'
        ],
        'hr_name': [
            r'hr\s*name', r'name', r'contact\s*person', r'recruiter', r'person', r'poc'
        ],
        'designation': [
            r'designation', r'title', r'position', r'role', r'job\s*title'
        ],
        'email': [
            r'email', r'e-mail', r'mail', r'email\s*id', r'email\s*address'
        ],
        'phone': [
            r'phone', r'mobile', r'contact', r'number', r'tel', r'cell', r'whatsapp'
        ],
        'linkedin_url': [
            r'linkedin', r'profile', r'url', r'link', r'social'
        ]
    }
    
    def __init__(self, allowed_extensions: set = None):
        """Initialize the file processor."""
        self.allowed_extensions = allowed_extensions or {'csv', 'xlsx', 'xls'}
    
    def is_allowed_file(self, filename: str) -> bool:
        """Check if the file extension is allowed."""
        return '.' in filename and \
               filename.rsplit('.', 1)[1].lower() in self.allowed_extensions
    
    def _normalize_phone(self, phone: Any) -> str:
        """Normalize phone number by removing non-digit characters."""
        if pd.isna(phone) or phone is None:
            return ""
        phone_str = str(phone)
        # Remove all non-digit characters
        digits = re.sub(r'\D', '', phone_str)
        # Handle scientific notation in Excel (e.g., 9.90409e+09)
        if 'e' in phone_str.lower() or '.' in phone_str:
            try:
                digits = str(int(float(phone_str)))
            except (ValueError, OverflowError):
                pass
        return digits
    
    def _normalize_email(self, email: Any) -> str:
        """Normalize email by lowercasing and stripping whitespace."""
        if pd.isna(email) or email is None:
            return ""
        return str(email).lower().strip()
    
    def _normalize_name(self, name: Any) -> str:
        """Normalize name by lowercasing, stripping, and removing extra spaces."""
        if pd.isna(name) or name is None:
            return ""
        name_str = str(name).lower().strip()
        # Remove extra whitespace
        name_str = re.sub(r'\s+', ' ', name_str)
        return name_str
    
    def _normalize_text(self, text: Any) -> str:
        """Generic text normalization."""
        if pd.isna(text) or text is None:
            return ""
        return str(text).strip()
    
    def _match_column(self, column_name: str, field_type: str) -> bool:
        """Check if a column name matches patterns for a field type."""
        column_lower = column_name.lower().strip()
        patterns = self.COLUMN_PATTERNS.get(field_type, [])
        for pattern in patterns:
            if re.search(pattern, column_lower):
                return True
        return False
    
    def _infer_column_mapping(self, columns: List[str]) -> Dict[str, Optional[str]]:
        """
        Infer column mapping based on column names.
        Returns a dict mapping field names to actual column names.
        """
        mapping = {field: None for field in self.COLUMN_PATTERNS.keys()}
        used_columns = set()
        
        # Priority-based matching (more specific patterns first)
        priority_order = ['email', 'phone', 'hr_name', 'designation', 
                          'company_name', 'location', 'linkedin_url']
        
        for field in priority_order:
            for col in columns:
                if col in used_columns:
                    continue
                if self._match_column(col, field):
                    mapping[field] = col
                    used_columns.add(col)
                    break
        
        return mapping
    
    def _infer_column_by_position(self, df: pd.DataFrame) -> Dict[str, int]:
        """
        Infer column positions based on typical Excel structure.
        Used when column names are not descriptive (e.g., Unnamed: 0).
        """
        # Based on the sample file structure:
        # Col 0: Company Name, Col 1: Location, Col 2: HR Name,
        # Col 3: Designation, Col 4: Email, Col 5: Phone, Col 6+: LinkedIn/Others
        position_mapping = {
            'company_name': 0,
            'location': 1,
            'hr_name': 2,
            'designation': 3,
            'email': 4,
            'phone': 5,
            'linkedin_url': 6
        }
        
        # Validate that we have enough columns
        num_cols = len(df.columns)
        return {k: v for k, v in position_mapping.items() if v < num_cols}
    
    def _read_excel_file(self, filepath: str) -> pd.DataFrame:
        """Read an Excel file and return a DataFrame."""
        try:
            df = pd.read_excel(filepath, engine='openpyxl')
            return df
        except Exception as e:
            # Try with xlrd for older .xls files
            try:
                df = pd.read_excel(filepath, engine='xlrd')
                return df
            except Exception:
                raise ValueError(f"Failed to read Excel file: {str(e)}")
    
    def _read_csv_file(self, filepath: str) -> pd.DataFrame:
        """Read a CSV file and return a DataFrame."""
        encodings = ['utf-8', 'latin-1', 'cp1252']
        for encoding in encodings:
            try:
                df = pd.read_csv(filepath, encoding=encoding)
                return df
            except UnicodeDecodeError:
                continue
            except Exception as e:
                raise ValueError(f"Failed to read CSV file: {str(e)}")
        raise ValueError("Failed to read CSV file with any encoding")
    
    def process_file(self, filepath: str, filename: str) -> ParsedFile:
        """
        Process a single file and extract HR records.
        
        Args:
            filepath: Full path to the file
            filename: Original filename for reference
            
        Returns:
            ParsedFile object containing extracted records
        """
        parsed_file = ParsedFile(filename=filename)
        
        try:
            # Read the file based on extension
            ext = filename.rsplit('.', 1)[1].lower()
            if ext in ('xlsx', 'xls'):
                df = self._read_excel_file(filepath)
            else:
                df = self._read_csv_file(filepath)
            
            if df.empty:
                parsed_file.parsing_errors.append("File is empty")
                return parsed_file
            
            # Check if columns are unnamed (positional inference needed)
            columns = df.columns.tolist()
            unnamed_count = sum(1 for c in columns if str(c).startswith('Unnamed'))
            
            if unnamed_count > len(columns) / 2:
                # Use positional inference
                position_map = self._infer_column_by_position(df)
                
                for idx, row in df.iterrows():
                    try:
                        record = HRRecord(
                            company_name=self._normalize_text(
                                row.iloc[position_map.get('company_name', 0)] if position_map.get('company_name') is not None else ""
                            ),
                            location=self._normalize_text(
                                row.iloc[position_map.get('location', 1)] if position_map.get('location') is not None else ""
                            ),
                            hr_name=self._normalize_name(
                                row.iloc[position_map.get('hr_name', 2)] if position_map.get('hr_name') is not None else ""
                            ),
                            designation=self._normalize_text(
                                row.iloc[position_map.get('designation', 3)] if position_map.get('designation') is not None else ""
                            ),
                            email=self._normalize_email(
                                row.iloc[position_map.get('email', 4)] if position_map.get('email') is not None else ""
                            ),
                            phone=self._normalize_phone(
                                row.iloc[position_map.get('phone', 5)] if position_map.get('phone') is not None else ""
                            ),
                            linkedin_url=self._normalize_text(
                                row.iloc[position_map.get('linkedin_url', 6)] if position_map.get('linkedin_url') is not None else ""
                            ),
                            source_file=filename,
                            row_number=int(idx) + 2  # +2 for header row and 0-indexing
                        )
                        
                        # Only add records that have at least some identifying info
                        if record.email or record.phone or record.hr_name:
                            parsed_file.records.append(record)
                            
                    except Exception as e:
                        parsed_file.parsing_errors.append(f"Row {idx + 2}: {str(e)}")
            else:
                # Use column name inference
                column_map = self._infer_column_mapping(columns)
                
                for idx, row in df.iterrows():
                    try:
                        record = HRRecord(
                            company_name=self._normalize_text(
                                row[column_map['company_name']] if column_map['company_name'] else ""
                            ),
                            location=self._normalize_text(
                                row[column_map['location']] if column_map['location'] else ""
                            ),
                            hr_name=self._normalize_name(
                                row[column_map['hr_name']] if column_map['hr_name'] else ""
                            ),
                            designation=self._normalize_text(
                                row[column_map['designation']] if column_map['designation'] else ""
                            ),
                            email=self._normalize_email(
                                row[column_map['email']] if column_map['email'] else ""
                            ),
                            phone=self._normalize_phone(
                                row[column_map['phone']] if column_map['phone'] else ""
                            ),
                            linkedin_url=self._normalize_text(
                                row[column_map['linkedin_url']] if column_map['linkedin_url'] else ""
                            ),
                            source_file=filename,
                            row_number=int(idx) + 2
                        )
                        
                        if record.email or record.phone or record.hr_name:
                            parsed_file.records.append(record)
                            
                    except Exception as e:
                        parsed_file.parsing_errors.append(f"Row {idx + 2}: {str(e)}")
            
            parsed_file.total_rows = len(df)
            
        except Exception as e:
            parsed_file.parsing_errors.append(f"File processing error: {str(e)}")
        
        return parsed_file
    
    def process_multiple_files(self, file_paths: List[Tuple[str, str]]) -> List[ParsedFile]:
        """
        Process multiple files.
        
        Args:
            file_paths: List of (filepath, filename) tuples
            
        Returns:
            List of ParsedFile objects
        """
        results = []
        for filepath, filename in file_paths:
            parsed = self.process_file(filepath, filename)
            results.append(parsed)
        return results
