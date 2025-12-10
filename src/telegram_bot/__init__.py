"""
Telegram bot module following SOLID principles and PEP8 standards
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, List, Dict
from pathlib import Path
import requests
import logging


@dataclass
class TelegramConfig:
    """Telegram bot configuration"""
    bot_token: str
    chat_id: str
    api_url: Optional[str] = None
    timeout: int = 10
    max_message_length: int = 4096
    
    def __post_init__(self):
        if not self.api_url:
            self.api_url = f"https://api.telegram.org/bot{self.bot_token}"


@dataclass
class SendResult:
    """Result of message sending operation"""
    success: bool
    message_count: int = 1
    error_message: Optional[str] = None
    response_data: Optional[Dict] = None


class ITelegramSender(ABC):
    """Interface for Telegram message sender"""
    
    @abstractmethod
    def send_message(self, text: str, chat_id: Optional[str] = None) -> SendResult:
        """Send a message to Telegram chat"""
        pass


class ITextSplitter(ABC):
    """Interface for text splitting"""
    
    @abstractmethod
    def split_text(self, text: str, max_length: int) -> List[str]:
        """Split text into chunks"""
        pass


class IFileReader(ABC):
    """Interface for file reading"""
    
    @abstractmethod
    def read_file(self, file_path: str) -> Optional[str]:
        """Read text from file"""
        pass


class SmartTextSplitter(ITextSplitter):
    """Smart text splitter that preserves line breaks"""
    
    def split_text(self, text: str, max_length: int) -> List[str]:
        """Split text into chunks preserving structure"""
        if len(text) <= max_length:
            return [text]
        
        parts = []
        current_part = ""
        
        lines = text.split('\n')
        
        for line in lines:
            # If adding this line exceeds limit
            if len(current_part) + len(line) + 1 > max_length:
                # Save current part if it has content
                if current_part:
                    parts.append(current_part.rstrip('\n'))
                
                # If single line is too long, split it by words
                if len(line) > max_length:
                    words = line.split(' ')
                    word_part = ""
                    
                    for word in words:
                        if len(word_part) + len(word) + 1 <= max_length:
                            word_part += word + ' '
                        else:
                            if word_part:
                                parts.append(word_part.rstrip())
                            word_part = word + ' '
                    
                    current_part = word_part.rstrip() + '\n' if word_part.strip() else ""
                else:
                    current_part = line + '\n'
            else:
                current_part += line + '\n'
        
        # Add remaining part
        if current_part:
            parts.append(current_part.rstrip('\n'))
        
        return parts


class MultiEncodingFileReader(IFileReader):
    """File reader that tries multiple encodings"""
    
    def __init__(self):
        self.encodings = ['utf-8', 'cp1251', 'latin-1', 'ascii']
        self.logger = logging.getLogger(__name__)
    
    def read_file(self, file_path: str) -> Optional[str]:
        """Read file with multiple encoding attempts"""
        try:
            # Check if file exists
            if not Path(file_path).exists():
                self.logger.error(f"File not found: {file_path}")
                return None
            
            # Try different encodings
            for encoding in self.encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as file:
                        content = file.read()
                        self.logger.debug(f"Successfully read file with encoding: {encoding}")
                        return content
                except UnicodeDecodeError:
                    continue
            
            self.logger.error(f"Could not read file with any supported encoding: {file_path}")
            return None
            
        except Exception as e:
            self.logger.error(f"Error reading file {file_path}: {e}")
            return None


class TelegramBot(ITelegramSender):
    """Telegram bot implementation"""
    
    def __init__(
        self, 
        config: TelegramConfig,
        text_splitter: ITextSplitter
    ):
        self.config = config
        self.text_splitter = text_splitter
        self.logger = logging.getLogger(__name__)
    
    def send_message(self, text: str, chat_id: Optional[str] = None) -> SendResult:
        """Send message to Telegram chat with automatic splitting"""
        target_chat_id = chat_id or self.config.chat_id
        
        if not target_chat_id:
            return SendResult(
                success=False,
                error_message="Chat ID not specified"
            )
        
        # Split text if necessary
        text_parts = self.text_splitter.split_text(text, self.config.max_message_length)
        
        if len(text_parts) == 1:
            return self._send_single_message(target_chat_id, text_parts[0])
        else:
            return self._send_multiple_messages(target_chat_id, text_parts)
    
    def _send_single_message(self, chat_id: str, text: str) -> SendResult:
        """Send single message"""
        url = f"{self.config.api_url}/sendMessage"
        data = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML"
        }
        
        try:
            response = requests.post(
                url, 
                json=data, 
                timeout=self.config.timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get("ok"):
                    self.logger.info("Message sent successfully")
                    return SendResult(
                        success=True,
                        response_data=result
                    )
                else:
                    error_msg = result.get('description', 'Unknown API error')
                    self.logger.error(f"Telegram API error: {error_msg}")
                    return SendResult(
                        success=False,
                        error_message=f"API error: {error_msg}"
                    )
            else:
                self.logger.error(f"HTTP error: {response.status_code}")
                return SendResult(
                    success=False,
                    error_message=f"HTTP error: {response.status_code}"
                )
        
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Network error: {e}")
            return SendResult(
                success=False,
                error_message=f"Network error: {str(e)}"
            )
    
    def _send_multiple_messages(self, chat_id: str, text_parts: List[str]) -> SendResult:
        """Send multiple message parts"""
        success_count = 0
        total_parts = len(text_parts)
        
        self.logger.info(f"Sending {total_parts} message parts...")
        
        for i, part in enumerate(text_parts, 1):
            self.logger.info(f"Sending part {i}/{total_parts}...")
            
            result = self._send_single_message(chat_id, part)
            
            if result.success:
                success_count += 1
            else:
                self.logger.error(f"Failed to send part {i}: {result.error_message}")
                break
        
        if success_count == total_parts:
            self.logger.info(f"All {total_parts} parts sent successfully")
            return SendResult(
                success=True,
                message_count=total_parts
            )
        else:
            return SendResult(
                success=False,
                message_count=success_count,
                error_message=f"Sent only {success_count}/{total_parts} parts"
            )


class TelegramBotFactory:
    """Factory for creating Telegram bots"""
    
    @staticmethod
    def create_default_bot(bot_token: str, chat_id: str) -> TelegramBot:
        """Create Telegram bot with default components"""
        config = TelegramConfig(bot_token=bot_token, chat_id=chat_id)
        text_splitter = SmartTextSplitter()
        return TelegramBot(config, text_splitter)


class ReportGenerator:
    """Generator for operation reports"""
    
    @staticmethod
    def create_send_report(
        file_path: str,
        result: SendResult,
        text_length: int
    ) -> str:
        """Create detailed send operation report"""
        from datetime import datetime
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        report = f"""=== ОТЧЕТ ОТПРАВКИ TELEGRAM ===
Время: {timestamp}
Исходный файл: {file_path}
Размер текста: {text_length} символов
Количество сообщений: {result.message_count}
Статус: {'✓ Успешно' if result.success else '✗ Ошибка'}
"""
        
        if result.error_message:
            report += f"Ошибка: {result.error_message}\n"
        
        if result.success and result.message_count > 1:
            report += f"Сообщение было разбито на {result.message_count} частей\n"
        
        report += "\n" + "=" * 50 + "\n"
        
        return report