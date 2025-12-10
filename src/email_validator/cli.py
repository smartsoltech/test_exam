"""
Command Line Interface for Email Validator
"""

import argparse
import sys
import logging
from pathlib import Path
from typing import List

from . import (
    EmailValidatorFactory, 
    ValidationResult, 
    ValidationStatus,
    ValidationStatistics
)


class EmailValidatorCLI:
    """Command line interface for email validation"""
    
    def __init__(self):
        self.validator = EmailValidatorFactory.create_default_validator()
        self.setup_logging()
    
    def setup_logging(self) -> None:
        """Setup logging configuration"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    
    def parse_arguments(self) -> argparse.Namespace:
        """Parse command line arguments"""
        parser = argparse.ArgumentParser(
            description='Email Domain Validator - проверка MX-записей доменов',
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Примеры использования:
  python3 -m src.email_validator test@gmail.com user@yahoo.com
  python3 -m src.email_validator --file data/test_emails_sample.txt
  python3 -m src.email_validator --file data/test_emails_1200.txt --output reports/validation_results.txt
  python3 -m src.email_validator --interactive
            """
        )
        
        parser.add_argument(
            'emails', 
            nargs='*',
            help='Email адреса для проверки'
        )
        
        parser.add_argument(
            '--file', '-f',
            help='Файл со списком email адресов (по одному на строку)'
        )
        
        parser.add_argument(
            '--output', '-o',
            help='Файл для сохранения результатов'
        )
        
        parser.add_argument(
            '--format', 
            choices=['table', 'json', 'csv'],
            default='table',
            help='Формат вывода результатов (по умолчанию: table)'
        )
        
        parser.add_argument(
            '--timeout',
            type=int,
            default=5,
            help='Таймаут для DNS запросов в секундах (по умолчанию: 5)'
        )
        
        parser.add_argument(
            '--interactive', '-i',
            action='store_true',
            help='Интерактивный режим ввода email адресов'
        )
        
        parser.add_argument(
            '--verbose', '-v',
            action='store_true',
            help='Подробный вывод'
        )
        
        return parser.parse_args()
    
    def get_emails_from_file(self, file_path: str) -> List[str]:
        """Read emails from file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                emails = [line.strip() for line in file if line.strip()]
            return emails
        except FileNotFoundError:
            print(f"❌ Файл не найден: {file_path}")
            return []
        except Exception as e:
            print(f"❌ Ошибка чтения файла: {e}")
            return []
    
    def get_emails_interactive(self) -> List[str]:
        """Get emails from interactive input"""
        print("💬 Введите email адреса (по одному на строку, пустая строка для завершения):")
        emails = []
        
        try:
            while True:
                email = input("📧 Email: ").strip()
                if not email:
                    break
                emails.append(email)
        except KeyboardInterrupt:
            print("\n⏹️ Ввод прерван")
            return []
        
        return emails
    
    def format_results_table(self, results: List[ValidationResult]) -> str:
        """Format results as table"""
        if not results:
            return "Нет результатов для отображения"
        
        output = "=== РЕЗУЛЬТАТЫ ПРОВЕРКИ EMAIL-ДОМЕНОВ ===\n\n"
        output += f"Проверено адресов: {len(results)}\n"
        output += "-" * 80 + "\n"
        
        for result in results:
            status_icon = "✅" if result.status == ValidationStatus.VALID else "❌"
            output += f"{result.email:<40} | {status_icon} {result.status.value}\n"
        
        # Добавляем статистику
        stats = ValidationStatistics.calculate(results)
        output += "-" * 80 + "\n"
        output += f"📊 СТАТИСТИКА:\n"
        output += f"  • Всего проверено: {stats['total_count']}\n"
        output += f"  • Валидных доменов: {stats['valid_count']}\n"
        output += f"  • Процент успеха: {stats['success_rate']}%\n"
        
        return output
    
    def format_results_json(self, results: List[ValidationResult]) -> str:
        """Format results as JSON"""
        import json
        
        data = {
            'metadata': {
                'total_count': len(results),
                'timestamp': '2024-12-10'
            },
            'results': [],
            'statistics': ValidationStatistics.calculate(results)
        }
        
        for result in results:
            data['results'].append({
                'email': result.email,
                'status': result.status.value,
                'mx_records': result.mx_records,
                'error_message': result.error_message
            })
        
        return json.dumps(data, ensure_ascii=False, indent=2)
    
    def format_results_csv(self, results: List[ValidationResult]) -> str:
        """Format results as CSV"""
        import csv
        import io
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Header
        writer.writerow(['Email', 'Status', 'MX Records', 'Error Message'])
        
        # Data
        for result in results:
            mx_records = ';'.join(result.mx_records) if result.mx_records else ''
            writer.writerow([
                result.email,
                result.status.value,
                mx_records,
                result.error_message or ''
            ])
        
        return output.getvalue()
    
    def save_results(self, results: List[ValidationResult], output_file: str, format_type: str) -> None:
        """Save results to file"""
        try:
            # Создаем директорию если не существует
            Path(output_file).parent.mkdir(parents=True, exist_ok=True)
            
            if format_type == 'table':
                content = self.format_results_table(results)
            elif format_type == 'json':
                content = self.format_results_json(results)
            elif format_type == 'csv':
                content = self.format_results_csv(results)
            else:
                content = self.format_results_table(results)
            
            with open(output_file, 'w', encoding='utf-8') as file:
                file.write(content)
            
            print(f"💾 Результаты сохранены: {output_file}")
            
        except Exception as e:
            print(f"❌ Ошибка сохранения файла: {e}")
    
    def run(self) -> None:
        """Run the CLI application"""
        args = self.parse_arguments()
        
        if args.verbose:
            logging.getLogger().setLevel(logging.DEBUG)
        
        # Получаем список email адресов
        emails = []
        
        if args.interactive:
            emails = self.get_emails_interactive()
        elif args.file:
            emails = self.get_emails_from_file(args.file)
        elif args.emails:
            emails = args.emails
        else:
            print("❌ Не указаны email адреса для проверки")
            print("Используйте --help для справки")
            return
        
        if not emails:
            print("❌ Нет email адресов для проверки")
            return
        
        # Обновляем таймаут валидатора
        if args.timeout != 5:
            self.validator = EmailValidatorFactory.create_default_validator(timeout=args.timeout)
        
        print(f"🔍 Начинаем проверку {len(emails)} email адресов...")
        
        # Выполняем валидацию
        try:
            results = self.validator.validate_batch(emails)
        except Exception as e:
            print(f"❌ Критическая ошибка при валидации: {e}")
            return
        
        # Выводим результаты
        if args.format == 'table':
            output = self.format_results_table(results)
            print(output)
        elif args.format == 'json':
            output = self.format_results_json(results)
            print(output)
        elif args.format == 'csv':
            output = self.format_results_csv(results)
            print(output)
        
        # Сохраняем в файл если указан
        if args.output:
            self.save_results(results, args.output, args.format)
        
        print("\n✅ Проверка завершена!")


def main():
    """Entry point for CLI"""
    cli = EmailValidatorCLI()
    cli.run()


if __name__ == "__main__":
    main()