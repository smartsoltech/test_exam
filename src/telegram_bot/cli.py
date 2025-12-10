"""
Command Line Interface for Telegram Bot
"""

import argparse
import sys
import os
import logging
from pathlib import Path
from typing import Optional

from . import (
    TelegramBotFactory,
    MultiEncodingFileReader,
    ReportGenerator,
    SendResult
)

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # dotenv not installed, use only environment variables
    pass


class TelegramBotCLI:
    """Command line interface for Telegram bot"""
    
    def __init__(self):
        self.file_reader = MultiEncodingFileReader()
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
            description='Telegram Bot v2.0 - отправка текста в Telegram чат',
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Примеры использования:
  python3 -m src.telegram_bot message.txt
  python3 -m src.telegram_bot message.txt --output result.txt
  python3 -m src.telegram_bot message.txt --token YOUR_TOKEN --chat-id CHAT_ID
  python3 -m src.telegram_bot message.txt --save-only --output report.txt
  python3 -m src.telegram_bot --interactive

Настройка через .env файл:
  TELEGRAM_BOT_TOKEN=ваш_токен_бота
  TELEGRAM_CHAT_ID=ваш_chat_id
            """
        )
        
        parser.add_argument(
            'input_file', 
            nargs='?',
            help='Путь к текстовому файлу для отправки'
        )
        
        parser.add_argument(
            '--token',
            help='Токен Telegram бота (альтернатива TELEGRAM_BOT_TOKEN)'
        )
        
        parser.add_argument(
            '--chat-id',
            help='ID чата для отправки (альтернатива TELEGRAM_CHAT_ID)'
        )
        
        parser.add_argument(
            '--output', '-o',
            help='Файл для сохранения отчета о результатах'
        )
        
        parser.add_argument(
            '--save-only',
            action='store_true',
            help='Только сохранить в файл, не отправлять в Telegram'
        )
        
        parser.add_argument(
            '--telegram-only',
            action='store_true',
            help='Только отправить в Telegram, не сохранять в файл'
        )
        
        parser.add_argument(
            '--interactive', '-i',
            action='store_true',
            help='Интерактивный режим ввода параметров'
        )
        
        parser.add_argument(
            '--verbose', '-v',
            action='store_true',
            help='Подробный вывод'
        )
        
        return parser.parse_args()
    
    def interactive_input(self, args: argparse.Namespace) -> None:
        """Interactive parameter input"""
        try:
            if not args.input_file:
                args.input_file = input("📁 Введите путь к .txt файлу: ").strip()
            
            if not args.token and not os.getenv('TELEGRAM_BOT_TOKEN'):
                args.token = input("🔑 Введите токен бота: ").strip()
            
            if not args.chat_id and not os.getenv('TELEGRAM_CHAT_ID'):
                args.chat_id = input("💬 Введите ID чата: ").strip()
            
            if not args.output and not args.save_only and not args.telegram_only:
                save_choice = input("💾 Сохранить отчет в файл? (y/n): ").strip().lower()
                if save_choice in ['y', 'yes', 'да']:
                    args.output = input("📁 Введите имя файла для отчета: ").strip()
        
        except (KeyboardInterrupt, EOFError):
            print("\n⏹️ Ввод прерван")
            sys.exit(0)
    
    def validate_parameters(self, args: argparse.Namespace) -> tuple[bool, str]:
        """Validate input parameters"""
        if not args.input_file:
            return False, "Не указан путь к файлу. Используйте --help для справки"
        
        if not args.save_only:
            bot_token = args.token or os.getenv('TELEGRAM_BOT_TOKEN')
            if not bot_token:
                return False, "Не указан токен бота. Установите TELEGRAM_BOT_TOKEN в .env или используйте --token"
            
            chat_id = args.chat_id or os.getenv('TELEGRAM_CHAT_ID')
            if not chat_id:
                return False, "Не указан ID чата. Установите TELEGRAM_CHAT_ID в .env или используйте --chat-id"
        
        if not Path(args.input_file).exists():
            return False, f"Файл не существует: {args.input_file}"
        
        return True, ""
    
    def save_report(self, report: str, output_file: str) -> bool:
        """Save report to file"""
        try:
            # Create directory if it doesn't exist
            Path(output_file).parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_file, 'w', encoding='utf-8') as file:
                file.write(report)
            
            print(f"💾 Отчет сохранен: {output_file}")
            return True
            
        except Exception as e:
            print(f"❌ Ошибка сохранения отчета: {e}")
            return False
    
    def run(self) -> None:
        """Run the CLI application"""
        args = self.parse_arguments()
        
        if args.verbose:
            logging.getLogger().setLevel(logging.DEBUG)
        
        print("🤖 Telegram Bot v2.0")
        print("=" * 40)
        
        # Interactive mode
        if args.interactive or not args.input_file:
            self.interactive_input(args)
        
        # Validate parameters
        is_valid, error_message = self.validate_parameters(args)
        if not is_valid:
            print(f"❌ {error_message}")
            return
        
        # Read input file
        print(f"📁 Читаем файл: {args.input_file}")
        text_content = self.file_reader.read_file(args.input_file)
        
        if text_content is None:
            print("❌ Не удалось прочитать файл")
            return
        
        if not text_content.strip():
            print("❌ Файл пустой")
            return
        
        print(f"📊 Прочитано {len(text_content)} символов")
        
        # Initialize result variables
        send_result = SendResult(success=True)
        error_message = None
        
        # Send to Telegram (unless save_only mode)
        if not args.save_only:
            bot_token = args.token or os.getenv('TELEGRAM_BOT_TOKEN')
            chat_id = args.chat_id or os.getenv('TELEGRAM_CHAT_ID')
            
            print(f"📤 Отправляем сообщение в чат: {chat_id}")
            
            bot = TelegramBotFactory.create_default_bot(bot_token, chat_id)
            send_result = bot.send_message(text_content, chat_id)
            
            if not send_result.success:
                error_message = send_result.error_message
        else:
            print("💾 Режим только сохранения - пропускаем отправку в Telegram")
        
        # Generate report
        report = ReportGenerator.create_send_report(
            args.input_file,
            send_result,
            len(text_content)
        )
        
        # Save report if needed
        if args.output or (not args.telegram_only and not args.save_only):
            output_file = args.output
            if not output_file:
                # Generate default filename
                input_path = Path(args.input_file)
                output_file = f"reports/telegram_report_{input_path.stem}.txt"
            
            self.save_report(report, output_file)
        
        # Print results
        if send_result.success:
            print("\n✅ Операция выполнена успешно!")
            if not args.save_only:
                if send_result.message_count > 1:
                    print(f"📱 Отправлено {send_result.message_count} сообщений в Telegram")
                else:
                    print("📱 Сообщение отправлено в Telegram")
        else:
            print("\n❌ Операция завершена с ошибками")
            if error_message:
                print(f"Ошибка: {error_message}")


def main():
    """Entry point for CLI"""
    try:
        cli = TelegramBotCLI()
        cli.run()
    except KeyboardInterrupt:
        print("\n⏹️ Операция прервана пользователем")
    except Exception as e:
        print(f"\n❌ Критическая ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()