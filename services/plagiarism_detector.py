"""
Plagiarism Detection Service
Core logic for detecting plagiarism in HR records across multiple files.
"""

from typing import Dict, List, Set, Tuple, Optional, Any
from dataclasses import dataclass, field
from collections import defaultdict
import re

from services.file_processor import HRRecord, ParsedFile


@dataclass
class PlagiarismMatch:
    """Represents a single plagiarism match between records."""
    record1: HRRecord
    record2: HRRecord
    match_type: str  # 'phone', 'email', 'hr_name', 'combined'
    match_score: float  # 0-1 scale
    matched_fields: Dict[str, bool] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            'record1': self.record1.to_dict(),
            'record2': self.record2.to_dict(),
            'match_type': self.match_type,
            'match_score': self.match_score,
            'matched_fields': self.matched_fields,
            'file1': self.record1.source_file,
            'file2': self.record2.source_file,
            'row1': self.record1.row_number,
            'row2': self.record2.row_number
        }


@dataclass
class FilePlagiarismSummary:
    """Summary of plagiarism for a pair of files."""
    file1: str
    file2: str
    total_matches: int = 0
    phone_matches: int = 0
    email_matches: int = 0
    name_matches: int = 0
    combined_matches: int = 0
    plagiarism_percentage: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            'file1': self.file1,
            'file2': self.file2,
            'total_matches': self.total_matches,
            'phone_matches': self.phone_matches,
            'email_matches': self.email_matches,
            'name_matches': self.name_matches,
            'combined_matches': self.combined_matches,
            'plagiarism_percentage': round(self.plagiarism_percentage, 2)
        }


@dataclass
class PlagiarismReport:
    """Complete plagiarism report for all uploaded files."""
    matches: List[PlagiarismMatch] = field(default_factory=list)
    file_summaries: List[FilePlagiarismSummary] = field(default_factory=list)
    total_files: int = 0
    total_records_analyzed: int = 0
    total_matches_found: int = 0
    critical_matches: int = 0  # Matches with score > threshold
    severity: str = "low"  # low, medium, high, critical
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            'matches': [m.to_dict() for m in self.matches],
            'file_summaries': [s.to_dict() for s in self.file_summaries],
            'total_files': self.total_files,
            'total_records_analyzed': self.total_records_analyzed,
            'total_matches_found': self.total_matches_found,
            'critical_matches': self.critical_matches,
            'severity': self.severity
        }


class PlagiarismDetector:
    """
    Service for detecting plagiarism in HR records.
    
    Plagiarism is detected based on:
    - Phone number matches (highest priority)
    - Email matches (highest priority)
    - HR name matches (important)
    
    Location and company name are NOT considered for plagiarism
    as multiple students can legitimately contact companies in the same city.
    """
    
    def __init__(self, weights: Dict[str, float] = None, threshold: float = 0.5):
        """
        Initialize the plagiarism detector.
        
        Args:
            weights: Dictionary of field weights for scoring
            threshold: Minimum score to flag as plagiarism
        """
        self.weights = weights or {
            'phone': 0.35,
            'email': 0.35,
            'hr_name': 0.30
        }
        self.threshold = threshold
    
    def _normalize_for_comparison(self, text: str) -> str:
        """Normalize text for comparison."""
        if not text:
            return ""
        # Remove all non-alphanumeric characters and lowercase
        return re.sub(r'[^a-z0-9]', '', text.lower())
    
    def _phone_matches(self, phone1: str, phone2: str) -> bool:
        """
        Check if two phone numbers match.
        Handles variations in formatting.
        """
        if not phone1 or not phone2:
            return False
        
        # Already normalized during parsing, but ensure clean comparison
        p1 = re.sub(r'\D', '', phone1)
        p2 = re.sub(r'\D', '', phone2)
        
        if not p1 or not p2:
            return False
        
        # Check if one is a suffix of the other (handles country codes)
        if len(p1) >= 10 and len(p2) >= 10:
            return p1[-10:] == p2[-10:]
        
        return p1 == p2
    
    def _email_matches(self, email1: str, email2: str) -> bool:
        """
        Check if two emails match.
        """
        if not email1 or not email2:
            return False
        
        # Normalize and compare
        e1 = self._normalize_for_comparison(email1)
        e2 = self._normalize_for_comparison(email2)
        
        return e1 == e2 and len(e1) > 3  # Avoid matching empty/very short strings
    
    def _name_matches(self, name1: str, name2: str) -> bool:
        """
        Check if two names match.
        Uses fuzzy matching to handle variations.
        """
        if not name1 or not name2:
            return False
        
        n1 = self._normalize_for_comparison(name1)
        n2 = self._normalize_for_comparison(name2)
        
        if not n1 or not n2 or len(n1) < 3 or len(n2) < 3:
            return False
        
        # Exact match
        if n1 == n2:
            return True
        
        # One contains the other (for partial name matches)
        if n1 in n2 or n2 in n1:
            # Only if the contained string is substantial
            min_len = min(len(n1), len(n2))
            if min_len >= 5:
                return True
        
        # Simple similarity check (character overlap)
        common_chars = len(set(n1) & set(n2))
        max_len = max(len(set(n1)), len(set(n2)))
        if max_len > 0 and common_chars / max_len > 0.8:
            # Additional check: same length range
            if abs(len(n1) - len(n2)) <= 2:
                return True
        
        return False
    
    def _calculate_match_score(self, matched_fields: Dict[str, bool]) -> float:
        """
        Calculate the plagiarism score based on matched fields.
        """
        score = 0.0
        for field, matched in matched_fields.items():
            if matched and field in self.weights:
                score += self.weights[field]
        return score
    
    def _compare_records(self, record1: HRRecord, record2: HRRecord) -> Optional[PlagiarismMatch]:
        """
        Compare two HR records and return a match if plagiarism is detected.
        """
        # Don't compare records from the same file
        if record1.source_file == record2.source_file:
            return None
        
        matched_fields = {
            'phone': self._phone_matches(record1.phone, record2.phone),
            'email': self._email_matches(record1.email, record2.email),
            'hr_name': self._name_matches(record1.hr_name, record2.hr_name)
        }
        
        # At least one field must match
        if not any(matched_fields.values()):
            return None
        
        score = self._calculate_match_score(matched_fields)
        
        # Determine match type
        if matched_fields['phone'] and matched_fields['email']:
            if matched_fields['hr_name']:
                match_type = 'combined'
            else:
                match_type = 'phone_email'
        elif matched_fields['phone'] and matched_fields['hr_name']:
            match_type = 'phone_name'
        elif matched_fields['email'] and matched_fields['hr_name']:
            match_type = 'email_name'
        elif matched_fields['phone']:
            match_type = 'phone'
        elif matched_fields['email']:
            match_type = 'email'
        else:
            match_type = 'hr_name'
        
        return PlagiarismMatch(
            record1=record1,
            record2=record2,
            match_type=match_type,
            match_score=score,
            matched_fields=matched_fields
        )
    
    def detect_plagiarism(self, parsed_files: List[ParsedFile]) -> PlagiarismReport:
        """
        Detect plagiarism across multiple parsed files.
        
        Args:
            parsed_files: List of ParsedFile objects to analyze
            
        Returns:
            PlagiarismReport with all matches and statistics
        """
        report = PlagiarismReport(
            total_files=len(parsed_files),
            total_records_analyzed=sum(len(pf.records) for pf in parsed_files)
        )
        
        # Build lookup tables for efficient comparison
        # Group records by normalized phone, email, and name
        phone_index: Dict[str, List[HRRecord]] = defaultdict(list)
        email_index: Dict[str, List[HRRecord]] = defaultdict(list)
        name_index: Dict[str, List[HRRecord]] = defaultdict(list)
        
        for parsed_file in parsed_files:
            for record in parsed_file.records:
                if record.phone:
                    phone_key = re.sub(r'\D', '', record.phone)
                    if len(phone_key) >= 10:
                        phone_key = phone_key[-10:]
                    if phone_key:
                        phone_index[phone_key].append(record)
                
                if record.email:
                    email_key = self._normalize_for_comparison(record.email)
                    if email_key:
                        email_index[email_key].append(record)
                
                if record.hr_name:
                    name_key = self._normalize_for_comparison(record.hr_name)
                    if name_key and len(name_key) >= 3:
                        name_index[name_key].append(record)
        
        # Track unique matches to avoid duplicates
        seen_matches: Set[Tuple[str, int, str, int]] = set()
        file_pair_stats: Dict[Tuple[str, str], FilePlagiarismSummary] = {}
        
        # Find matches using indexes
        def process_index(index: Dict[str, List[HRRecord]]):
            for key, records in index.items():
                if len(records) < 2:
                    continue
                
                # Compare all pairs of records with the same key
                for i in range(len(records)):
                    for j in range(i + 1, len(records)):
                        r1, r2 = records[i], records[j]
                        
                        # Skip same file comparisons
                        if r1.source_file == r2.source_file:
                            continue
                        
                        # Create unique key for this match pair
                        match_key = tuple(sorted([
                            (r1.source_file, r1.row_number),
                            (r2.source_file, r2.row_number)
                        ]))
                        match_key_flat = (
                            match_key[0][0], match_key[0][1],
                            match_key[1][0], match_key[1][1]
                        )
                        
                        if match_key_flat in seen_matches:
                            continue
                        
                        # Full comparison
                        match = self._compare_records(r1, r2)
                        if match and match.match_score >= self.threshold:
                            seen_matches.add(match_key_flat)
                            report.matches.append(match)
                            
                            # Update file pair statistics
                            file_pair = tuple(sorted([r1.source_file, r2.source_file]))
                            if file_pair not in file_pair_stats:
                                file_pair_stats[file_pair] = FilePlagiarismSummary(
                                    file1=file_pair[0],
                                    file2=file_pair[1]
                                )
                            
                            summary = file_pair_stats[file_pair]
                            summary.total_matches += 1
                            
                            if match.matched_fields.get('phone'):
                                summary.phone_matches += 1
                            if match.matched_fields.get('email'):
                                summary.email_matches += 1
                            if match.matched_fields.get('hr_name'):
                                summary.name_matches += 1
                            if match.match_type == 'combined':
                                summary.combined_matches += 1
        
        # Process all indexes
        process_index(phone_index)
        process_index(email_index)
        process_index(name_index)
        
        # Calculate plagiarism percentages and finalize summaries
        for file_pair, summary in file_pair_stats.items():
            # Find the record counts for these files
            file1_count = next(
                (len(pf.records) for pf in parsed_files if pf.filename == summary.file1), 0
            )
            file2_count = next(
                (len(pf.records) for pf in parsed_files if pf.filename == summary.file2), 0
            )
            
            min_count = min(file1_count, file2_count) if file1_count and file2_count else 1
            summary.plagiarism_percentage = (summary.total_matches / min_count) * 100
            report.file_summaries.append(summary)
        
        # Sort summaries by plagiarism percentage
        report.file_summaries.sort(key=lambda x: x.plagiarism_percentage, reverse=True)
        
        # Sort matches by score
        report.matches.sort(key=lambda x: x.match_score, reverse=True)
        
        # Calculate overall statistics
        report.total_matches_found = len(report.matches)
        report.critical_matches = sum(1 for m in report.matches if m.match_score >= 0.7)
        
        # Determine severity
        if report.critical_matches > 10 or (report.file_summaries and 
                                             report.file_summaries[0].plagiarism_percentage > 50):
            report.severity = "critical"
        elif report.critical_matches > 5 or (report.file_summaries and 
                                              report.file_summaries[0].plagiarism_percentage > 30):
            report.severity = "high"
        elif report.total_matches_found > 10 or (report.file_summaries and 
                                                   report.file_summaries[0].plagiarism_percentage > 15):
            report.severity = "medium"
        else:
            report.severity = "low"
        
        return report
    
    def get_detailed_match_explanation(self, match: PlagiarismMatch) -> str:
        """
        Generate a human-readable explanation for a match.
        """
        parts = []
        r1, r2 = match.record1, match.record2
        
        parts.append(f"Match found between '{r1.source_file}' (Row {r1.row_number}) "
                     f"and '{r2.source_file}' (Row {r2.row_number})")
        parts.append(f"Match Score: {match.match_score:.0%}")
        
        if match.matched_fields.get('phone'):
            parts.append(f"  • Phone numbers match: {r1.phone}")
        if match.matched_fields.get('email'):
            parts.append(f"  • Email addresses match: {r1.email}")
        if match.matched_fields.get('hr_name'):
            parts.append(f"  • HR names match: '{r1.hr_name}' ↔ '{r2.hr_name}'")
        
        parts.append(f"  • Company 1: {r1.company_name or 'N/A'}")
        parts.append(f"  • Company 2: {r2.company_name or 'N/A'}")
        
        return "\n".join(parts)
