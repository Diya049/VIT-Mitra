"""
Minimal validation utilities for chatbot accuracy.
Use this lightweight version to start, expand later as needed.
"""

import re


class DataValidator:
    """Essential validators for chatbot accuracy."""
    
    @staticmethod
    def normalize_faculty_name(name: str) -> str:
        """Normalize faculty name for consistent matching."""
        if not name:
            return ""
        
        # Remove titles like Dr., Prof., etc.
        name = re.sub(r'\b(Dr\.|Dr|Prof\.|Prof|Mr\.|Mr|Ms\.|Ms)\b', '', name, flags=re.IGNORECASE)
        
        # Normalize whitespace and title case
        name = re.sub(r'\s+', ' ', name).strip().title()
        
        return name
    
    @staticmethod
    def normalize_school_name(school: str) -> str:
        """Normalize school name for consistent matching."""
        if not school:
            return ""
        
        # Convert to uppercase for acronyms like SCOPE, SENSE
        school = school.strip().upper()
        
        # Handle common variations
        school_map = {
            'COMPUTER SCIENCE': 'SCOPE',
            'ELECTRONICS': 'SENSE',
            'MECHANICAL': 'SMEC',
            'BUSINESS': 'VSB'
        }
        
        return school_map.get(school, school)
    
    @staticmethod
    def normalize_program_name(program: str) -> str:
        """Normalize program name for consistent matching."""
        if not program:
            return ""
        
        program = program.strip().upper()
        
        # Handle common abbreviations
        program_map = {
            'COMPUTER SCIENCE': 'CSE',
            'CS': 'CSE',
            'ELECTRONICS': 'ECE',
            'EC': 'ECE',
            'MECHANICAL': 'MECH',
            'ME': 'MECH'
        }
        
        return program_map.get(program, program)
    
    @staticmethod
    def is_valid_entity(entity_value: str) -> bool:
        """Check if entity value is valid (not empty, reasonable length)."""
        if not entity_value:
            return False
        
        cleaned = entity_value.strip()
        
        # Must have at least 2 characters
        if len(cleaned) < 2:
            return False
        
        # Should not be too long (likely an error)
        if len(cleaned) > 100:
            return False
        
        return True


def sanitize_text(text: str) -> str:
    """Clean and format text for safe output."""
    if not text:
        return ""
    
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text
