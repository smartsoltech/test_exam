"""
Email validation module following SOLID principles and PEP8 standards
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Optional
import re
import dns.resolver
import logging


class ValidationStatus(Enum):
    """Email validation status enumeration"""
    VALID = "домен валиден"
    DOMAIN_NOT_EXISTS = "домен отсутствует" 
    MX_RECORDS_INVALID = "MX-записи отсутствуют или некорректны"
    INVALID_FORMAT = "некорректный формат email"


@dataclass
class ValidationResult:
    """Email validation result data class"""
    email: str
    status: ValidationStatus
    mx_records: Optional[List[str]] = None
    error_message: Optional[str] = None


class IEmailValidator(ABC):
    """Email validator interface"""
    
    @abstractmethod
    def validate(self, email: str) -> ValidationResult:
        """Validate single email address"""
        pass
    
    @abstractmethod
    def validate_batch(self, emails: List[str]) -> List[ValidationResult]:
        """Validate multiple email addresses"""
        pass


class IEmailFormatValidator(ABC):
    """Email format validator interface"""
    
    @abstractmethod
    def is_valid_format(self, email: str) -> bool:
        """Check if email format is valid"""
        pass


class IDomainValidator(ABC):
    """Domain validator interface"""
    
    @abstractmethod
    def validate_domain(self, domain: str) -> ValidationResult:
        """Validate domain MX records"""
        pass


class EmailFormatValidator(IEmailFormatValidator):
    """Email format validator implementation"""
    
    def __init__(self):
        self.pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    
    def is_valid_format(self, email: str) -> bool:
        """Check if email format is valid according to RFC standards"""
        return bool(self.pattern.match(email))


class DomainValidator(IDomainValidator):
    """Domain MX records validator implementation"""
    
    def __init__(self, timeout: int = 5):
        self.timeout = timeout
        self.logger = logging.getLogger(__name__)
    
    def validate_domain(self, domain: str) -> ValidationResult:
        """Validate domain by checking MX records"""
        try:
            mx_records = dns.resolver.resolve(domain, 'MX', lifetime=self.timeout)
            mx_list = [str(mx) for mx in mx_records]
            
            if mx_list:
                return ValidationResult(
                    email="", 
                    status=ValidationStatus.VALID,
                    mx_records=mx_list
                )
            else:
                return ValidationResult(
                    email="",
                    status=ValidationStatus.MX_RECORDS_INVALID,
                    error_message="No MX records found"
                )
                
        except dns.resolver.NXDOMAIN:
            return ValidationResult(
                email="",
                status=ValidationStatus.DOMAIN_NOT_EXISTS,
                error_message="Domain does not exist"
            )
            
        except (dns.resolver.NoAnswer, dns.resolver.Timeout) as e:
            return ValidationResult(
                email="",
                status=ValidationStatus.MX_RECORDS_INVALID,
                error_message=f"DNS query failed: {str(e)}"
            )
            
        except Exception as e:
            self.logger.error(f"Unexpected error validating domain {domain}: {e}")
            return ValidationResult(
                email="",
                status=ValidationStatus.MX_RECORDS_INVALID,
                error_message=f"Validation error: {str(e)}"
            )


class EmailValidator(IEmailValidator):
    """Main email validator implementation"""
    
    def __init__(
        self, 
        format_validator: IEmailFormatValidator,
        domain_validator: IDomainValidator
    ):
        self.format_validator = format_validator
        self.domain_validator = domain_validator
        self.logger = logging.getLogger(__name__)
    
    def validate(self, email: str) -> ValidationResult:
        """Validate single email address"""
        email = email.strip()
        
        if not email:
            return ValidationResult(
                email=email,
                status=ValidationStatus.INVALID_FORMAT,
                error_message="Empty email address"
            )
        
        # Check format first
        if not self.format_validator.is_valid_format(email):
            return ValidationResult(
                email=email,
                status=ValidationStatus.INVALID_FORMAT,
                error_message="Invalid email format"
            )
        
        # Extract domain
        domain = self._extract_domain(email)
        if not domain:
            return ValidationResult(
                email=email,
                status=ValidationStatus.INVALID_FORMAT,
                error_message="Could not extract domain"
            )
        
        # Validate domain
        domain_result = self.domain_validator.validate_domain(domain)
        domain_result.email = email
        
        return domain_result
    
    def validate_batch(self, emails: List[str]) -> List[ValidationResult]:
        """Validate multiple email addresses"""
        results = []
        
        for email in emails:
            try:
                result = self.validate(email)
                results.append(result)
            except Exception as e:
                self.logger.error(f"Error validating email {email}: {e}")
                results.append(ValidationResult(
                    email=email,
                    status=ValidationStatus.MX_RECORDS_INVALID,
                    error_message=f"Validation failed: {str(e)}"
                ))
        
        return results
    
    def _extract_domain(self, email: str) -> Optional[str]:
        """Extract domain from email address"""
        if '@' not in email:
            return None
        return email.split('@')[1]


class EmailValidatorFactory:
    """Factory for creating email validators"""
    
    @staticmethod
    def create_default_validator(timeout: int = 5) -> EmailValidator:
        """Create email validator with default implementations"""
        format_validator = EmailFormatValidator()
        domain_validator = DomainValidator(timeout=timeout)
        return EmailValidator(format_validator, domain_validator)


class ValidationStatistics:
    """Statistics calculator for validation results"""
    
    @staticmethod
    def calculate(results: List[ValidationResult]) -> Dict[str, any]:
        """Calculate validation statistics"""
        if not results:
            return {}
        
        total_count = len(results)
        status_counts = {}
        
        for result in results:
            status = result.status.value
            status_counts[status] = status_counts.get(status, 0) + 1
        
        valid_count = status_counts.get(ValidationStatus.VALID.value, 0)
        success_rate = round((valid_count / total_count) * 100, 1) if total_count > 0 else 0
        
        return {
            'total_count': total_count,
            'valid_count': valid_count,
            'success_rate': success_rate,
            'status_breakdown': status_counts,
            'failed_count': total_count - valid_count
        }