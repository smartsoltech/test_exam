"""
Integrated Email Validation and Telegram Notification Pipeline
Following SOLID principles and clean architecture
"""

import argparse
import sys
import os
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict

from src.email_validator import (
    EmailValidatorFactory,
    ValidationResult,
    ValidationStatus,
    ValidationStatistics
)
from src.telegram_bot import (
    TelegramBotFactory,
    MultiEncodingFileReader,
    ReportGenerator
)

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


class PipelineConfig:
    """Configuration for the validation pipeline"""
    
    def __init__(
        self,
        telegram_token: Optional[str] = None,
        telegram_chat_id: Optional[str] = None,
        dns_timeout: int = 5,
        output_dir: str = "reports"
    ):
        self.telegram_token = telegram_token or os.getenv('TELEGRAM_BOT_TOKEN')
        self.telegram_chat_id = telegram_chat_id or os.getenv('TELEGRAM_CHAT_ID')
        self.dns_timeout = dns_timeout
        self.output_dir = output_dir


class EmailValidationPipeline:
    """Main pipeline class for email validation and reporting"""
    
    def __init__(self, config: PipelineConfig):
        self.config = config
        self.email_validator = EmailValidatorFactory.create_default_validator(
            timeout=config.dns_timeout
        )
        self.file_reader = MultiEncodingFileReader()
        self.logger = logging.getLogger(__name__)
        
        # Initialize Telegram bot if credentials are available
        self.telegram_bot = None
        if config.telegram_token and config.telegram_chat_id:
            self.telegram_bot = TelegramBotFactory.create_default_bot(
                config.telegram_token,
                config.telegram_chat_id
            )
    
    def load_emails_from_file(self, file_path: str) -> List[str]:
        """Load emails from file"""
        content = self.file_reader.read_file(file_path)
        if not content:
            return []
        
        emails = [line.strip() for line in content.split('\n') if line.strip()]
        return emails
    
    def validate_emails(self, emails: List[str]) -> List[ValidationResult]:
        """Validate email addresses"""
        self.logger.info(f"Starting validation of {len(emails)} emails")
        return self.email_validator.validate_batch(emails)
    
    def generate_detailed_report(
        self,
        results: List[ValidationResult],
        emails_source: str
    ) -> str:
        """Generate comprehensive validation report"""
        timestamp = datetime.now().strftime("%d %B %Y г., %H:%M MSK")
        stats = ValidationStatistics.calculate(results)
        
        # Group results by status
        valid_emails = []
        missing_domains = []
        invalid_mx = []
        format_errors = []
        
        for result in results:
            if result.status == ValidationStatus.VALID:
                valid_emails.append(result.email)
            elif result.status == ValidationStatus.DOMAIN_NOT_EXISTS:
                missing_domains.append(result.email)
            elif result.status == ValidationStatus.MX_RECORDS_INVALID:
                invalid_mx.append(result.email)
            else:
                format_errors.append(result.email)
        
        report = f"""📧 АВТОМАТИЧЕСКИЙ ОТЧЕТ ПРОВЕРКИ EMAIL-ДОМЕНОВ
Дата: {timestamp}
Источник: {emails_source}
Система: Polza Email Validation Pipeline v2.0

🔍 РЕЗУЛЬТАТЫ ПРОВЕРКИ MX-ЗАПИСЕЙ:
"""
        
        if valid_emails:
            report += f"\n✅ ВАЛИДНЫЕ ДОМЕНЫ ({len(valid_emails)}):\n"
            for email in valid_emails[:20]:  # Show first 20
                report += f"• {email} → готов к outreach\n"
            if len(valid_emails) > 20:
                report += f"... и еще {len(valid_emails) - 20} адресов\n"
        
        if missing_domains:
            report += f"\n❌ НЕДОСТУПНЫЕ ДОМЕНЫ ({len(missing_domains)}):\n"
            for email in missing_domains[:15]:  # Show first 15
                report += f"• {email} → домен не существует\n"
            if len(missing_domains) > 15:
                report += f"... и еще {len(missing_domains) - 15} адресов\n"
        
        if invalid_mx:
            report += f"\n⚠️ ПРОБЛЕМЫ С MX-ЗАПИСЯМИ ({len(invalid_mx)}):\n"
            for email in invalid_mx[:15]:  # Show first 15
                report += f"• {email} → MX-записи недоступны\n"
            if len(invalid_mx) > 15:
                report += f"... и еще {len(invalid_mx) - 15} адресов\n"
        
        if format_errors:
            report += f"\n🔤 ОШИБКИ ФОРМАТА ({len(format_errors)}):\n"
            for email in format_errors[:10]:  # Show first 10
                report += f"• {email} → некорректный формат\n"
            if len(format_errors) > 10:
                report += f"... и еще {len(format_errors) - 10} адресов\n"
        
        success_rate = stats['success_rate']
        
        report += f"""
📊 СВОДНАЯ СТАТИСТИКА:
• Всего проверено: {stats['total_count']} email-адресов
• Готовы к outreach: {stats['valid_count']} адресов
• Процент готовности: {success_rate}%
• Требуют внимания: {stats['failed_count']} адресов

🚀 РЕКОМЕНДАЦИИ:
"""
        
        if success_rate >= 80:
            report += "• Отличный результат! Можно запускать кампанию\n"
        elif success_rate >= 60:
            report += "• Хороший результат, рекомендуется дополнительная проверка\n"
        elif success_rate >= 40:
            report += "• Средний результат, требуется чистка списка\n"
        else:
            report += "• Низкий результат, требуется серьезная ревизия списка\n"
        
        if missing_domains:
            report += "• Удалите недоступные домены из списка\n"
        
        if invalid_mx:
            report += "• Проверьте MX-записи проблемных доменов вручную\n"
        
        if format_errors:
            report += "• Исправьте ошибки форматирования email-адресов\n"
        
        report += f"""
🔧 ТЕХНИЧЕСКАЯ ИНФОРМАЦИЯ:
• Pipeline: Email Validator + Telegram Bot v2.0
• Метод проверки: DNS MX-запросы
• Время выполнения: {timestamp}
• Таймаут DNS: {self.config.dns_timeout} секунд

#polza #email #validation #outreach #automation"""
        
        return report
    
    def save_report(self, report: str, filename: str) -> str:
        """Save report to file and return file path"""
        # Ensure output directory exists
        output_dir = Path(self.config.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate full file path
        file_path = output_dir / filename
        
        try:
            with open(file_path, 'w', encoding='utf-8') as file:
                file.write(report)
            
            self.logger.info(f"Report saved to: {file_path}")
            return str(file_path)
            
        except Exception as e:
            self.logger.error(f"Error saving report: {e}")
            raise
    
    def send_to_telegram(self, report: str) -> bool:
        """Send report to Telegram"""
        if not self.telegram_bot:
            self.logger.warning("Telegram bot not initialized - skipping notification")
            return False
        
        try:
            result = self.telegram_bot.send_message(report)
            if result.success:
                self.logger.info("Report sent to Telegram successfully")
                if result.message_count > 1:
                    self.logger.info(f"Message split into {result.message_count} parts")
                return True
            else:
                self.logger.error(f"Failed to send to Telegram: {result.error_message}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error sending to Telegram: {e}")
            return False
    
    def run_validation(
        self,
        emails: List[str],
        source_description: str,
        send_telegram: bool = True,
        save_report: bool = True
    ) -> Dict[str, any]:
        """Run complete validation pipeline"""
        
        # Step 1: Validate emails
        self.logger.info(f"Starting validation of {len(emails)} emails")
        print(f"🔍 Проверяем {len(emails)} email-адресов...")
        
        validation_results = self.validate_emails(emails)
        
        # Step 2: Generate report
        self.logger.info("Generating detailed report")
        print("📝 Создаем подробный отчет...")
        
        report = self.generate_detailed_report(validation_results, source_description)
        
        # Step 3: Save report (if requested)
        saved_file = None
        if save_report:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"email_validation_report_{timestamp}.txt"
            saved_file = self.save_report(report, filename)
            print(f"💾 Отчет сохранен: {saved_file}")
        
        # Step 4: Send to Telegram (if requested and configured)
        telegram_sent = False
        if send_telegram and self.telegram_bot:
            print("📤 Отправляем отчет в Telegram...")
            telegram_sent = self.send_to_telegram(report)
            if telegram_sent:
                print("✅ Отчет отправлен в Telegram")
            else:
                print("❌ Ошибка отправки в Telegram")
        elif send_telegram:
            print("⚠️ Telegram не настроен - пропускаем отправку")
        
        # Calculate statistics
        stats = ValidationStatistics.calculate(validation_results)
        
        return {
            'validation_results': validation_results,
            'statistics': stats,
            'report': report,
            'saved_file': saved_file,
            'telegram_sent': telegram_sent
        }


class PipelineCLI:
    """Command line interface for the pipeline"""
    
    def __init__(self):
        self.setup_logging()
    
    def setup_logging(self):
        """Setup logging configuration"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    
    def parse_arguments(self) -> argparse.Namespace:
        """Parse command line arguments"""
        parser = argparse.ArgumentParser(
            description='Polza Email Validation Pipeline v2.0',
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Примеры использования:
  python3 email_pipeline.py data/test_emails_sample.txt
  python3 email_pipeline.py data/test_emails_1200.txt --no-telegram
  python3 email_pipeline.py emails.txt --output-dir custom_reports
  python3 email_pipeline.py --interactive
            """
        )
        
        parser.add_argument(
            'input_file',
            nargs='?',
            help='Файл со списком email адресов'
        )
        
        parser.add_argument(
            '--output-dir',
            default='reports',
            help='Директория для сохранения отчетов (по умолчанию: reports)'
        )
        
        parser.add_argument(
            '--no-telegram',
            action='store_true',
            help='Не отправлять отчет в Telegram'
        )
        
        parser.add_argument(
            '--no-save',
            action='store_true',
            help='Не сохранять отчет в файл'
        )
        
        parser.add_argument(
            '--timeout',
            type=int,
            default=5,
            help='Таймаут для DNS запросов (по умолчанию: 5 сек)'
        )
        
        parser.add_argument(
            '--interactive', '-i',
            action='store_true',
            help='Интерактивный режим'
        )
        
        parser.add_argument(
            '--verbose', '-v',
            action='store_true',
            help='Подробный вывод'
        )
        
        return parser.parse_args()
    
    def interactive_mode(self) -> tuple[str, bool]:
        """Interactive mode for input"""
        try:
            print("\n💬 Интерактивный режим")
            print("Выберите источник email адресов:")
            print("1. Файл со списком адресов")
            print("2. Ввод адресов вручную")
            
            choice = input("Ваш выбор (1-2): ").strip()
            
            if choice == '1':
                file_path = input("📁 Путь к файлу: ").strip()
                return file_path, True
            elif choice == '2':
                print("📧 Введите email адреса (по одному на строку, пустая строка для завершения):")
                emails = []
                while True:
                    email = input("Email: ").strip()
                    if not email:
                        break
                    emails.append(email)
                
                # Save to temporary file
                temp_file = "data/temp_emails.txt"
                Path(temp_file).parent.mkdir(parents=True, exist_ok=True)
                
                with open(temp_file, 'w', encoding='utf-8') as f:
                    for email in emails:
                        f.write(email + '\n')
                
                print(f"💾 Сохранено {len(emails)} адресов в {temp_file}")
                return temp_file, False
            else:
                print("❌ Неверный выбор")
                return "", False
                
        except (KeyboardInterrupt, EOFError):
            print("\n⏹️ Операция прервана")
            return "", False
    
    def run(self):
        """Run the CLI application"""
        args = self.parse_arguments()
        
        if args.verbose:
            logging.getLogger().setLevel(logging.DEBUG)
        
        print("🚀 Polza Email Validation Pipeline v2.0")
        print("=" * 60)
        
        # Determine input source
        input_file = args.input_file
        if args.interactive or not input_file:
            input_file, is_file = self.interactive_mode()
            if not input_file:
                return
        
        if not Path(input_file).exists():
            print(f"❌ Файл не найден: {input_file}")
            return
        
        # Initialize pipeline
        config = PipelineConfig(
            dns_timeout=args.timeout,
            output_dir=args.output_dir
        )
        
        pipeline = EmailValidationPipeline(config)
        
        # Load emails
        print(f"📖 Загружаем email адреса из: {input_file}")
        emails = pipeline.load_emails_from_file(input_file)
        
        if not emails:
            print("❌ Не найдено email адресов в файле")
            return
        
        print(f"📊 Загружено {len(emails)} email адресов")
        
        # Run validation pipeline
        try:
            results = pipeline.run_validation(
                emails=emails,
                source_description=input_file,
                send_telegram=not args.no_telegram,
                save_report=not args.no_save
            )
            
            # Print summary
            stats = results['statistics']
            print(f"\n📈 СВОДКА РЕЗУЛЬТАТОВ:")
            print(f"  ✅ Валидных адресов: {stats['valid_count']}")
            print(f"  ❌ Проблемных адресов: {stats['failed_count']}")
            print(f"  📊 Процент успеха: {stats['success_rate']}%")
            
            if results['saved_file']:
                print(f"  📁 Отчет сохранен: {results['saved_file']}")
            
            if results['telegram_sent']:
                print(f"  📱 Уведомление отправлено в Telegram")
            
            print("\n🎉 Pipeline выполнен успешно!")
            
        except Exception as e:
            print(f"❌ Критическая ошибка: {e}")
            logging.exception("Pipeline failed")


def main():
    """Entry point"""
    try:
        cli = PipelineCLI()
        cli.run()
    except KeyboardInterrupt:
        print("\n⏹️ Операция прервана пользователем")
    except Exception as e:
        print(f"\n❌ Критическая ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()