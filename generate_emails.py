#!/usr/bin/env python3
"""
Генератор тестовых email-адресов для демонстрации
Создает 1200 адресов: 60% реальных доменов, 40% фиктивных
"""

import random
import json
from typing import List


class EmailGenerator:
    """Генератор email-адресов для тестирования"""
    
    def __init__(self):
        self.real_domains = [
            'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'yandex.ru',
            'mail.ru', 'rambler.ru', 'google.com', 'microsoft.com', 'apple.com',
            'amazon.com', 'facebook.com', 'twitter.com', 'linkedin.com',
            'github.com', 'stackoverflow.com', 'reddit.com', 'telegram.org',
            'zoom.us', 'slack.com', 'dropbox.com', 'netflix.com',
            'spotify.com', 'adobe.com', 'salesforce.com', 'oracle.com',
            'ibm.com', 'intel.com', 'nvidia.com', 'amd.com',
            'hp.com', 'dell.com', 'lenovo.com', 'asus.com',
            'sony.com', 'samsung.com', 'lg.com', 'huawei.com',
            'xiaomi.com', 'airbnb.com', 'uber.com', 'lyft.com',
            'tesla.com', 'spacex.com', 'nasa.gov', 'mit.edu',
            'stanford.edu', 'harvard.edu', 'cambridge.org', 'oxford.ac.uk'
        ]
        
        self.fake_domains = [
            'fakecompany123.com', 'nonexistentdomain999.xyz', 'testsite404.org',
            'invalidbusiness.fake', 'notarealdomain.invalid', 'phantomcorp.void',
            'mockcompany.test', 'dummysite.error', 'fakebiz999.net',
            'testdomain123.fail', 'invalidcorp.null', 'phantombusiness.void',
            'mocksite404.error', 'dummycorp999.test', 'fakecompany404.xyz',
            'nonexistentbiz.invalid', 'testcorp123.fake', 'invalidsite999.null',
            'phantomcompany.void', 'mockbusiness404.error', 'dummysite123.test',
            'fakecorp999.fail', 'nonexistentsite.invalid', 'testbusiness404.fake',
            'invalidcompany123.null', 'phantomsite999.void', 'mockcompany123.error',
            'dummybiz404.test', 'fakesite999.fail', 'nonexistentcorp.invalid'
        ]
        
        self.local_parts = [
            'admin', 'support', 'info', 'contact', 'sales', 'marketing',
            'help', 'service', 'manager', 'director', 'ceo', 'cto',
            'hr', 'finance', 'accounting', 'legal', 'operations',
            'dev', 'developer', 'engineer', 'designer', 'analyst',
            'consultant', 'specialist', 'coordinator', 'assistant',
            'team', 'office', 'hello', 'welcome', 'inquiry',
            'john.smith', 'jane.doe', 'michael.johnson', 'sarah.williams',
            'david.brown', 'emma.davis', 'james.wilson', 'olivia.moore',
            'robert.taylor', 'sophia.anderson', 'william.thomas', 'isabella.jackson',
            'alex.petrov', 'maria.ivanova', 'dmitry.volkov', 'elena.sokolova',
            'user', 'test', 'demo', 'example', 'sample'
        ]

    def generate_emails(self, count: int = 1200) -> List[str]:
        """
        Генерирует список email-адресов
        
        Args:
            count: Количество адресов для генерации
            
        Returns:
            Список email-адресов
        """
        emails = []
        real_count = int(count * 0.6)  # 60% реальных доменов
        fake_count = count - real_count  # 40% фиктивных доменов
        
        # Генерируем email с реальными доменами
        for _ in range(real_count):
            local = random.choice(self.local_parts)
            domain = random.choice(self.real_domains)
            
            # Добавляем случайные числа к некоторым локальным частям
            if random.random() < 0.3:
                local += str(random.randint(1, 999))
                
            emails.append(f"{local}@{domain}")
        
        # Генерируем email с фиктивными доменами
        for _ in range(fake_count):
            local = random.choice(self.local_parts)
            domain = random.choice(self.fake_domains)
            
            # Добавляем случайные числа к некоторым локальным частям
            if random.random() < 0.4:
                local += str(random.randint(1, 999))
                
            emails.append(f"{local}@{domain}")
        
        # Перемешиваем список
        random.shuffle(emails)
        
        # Убираем дубликаты
        emails = list(set(emails))
        
        # Если после удаления дубликатов стало меньше, добавляем еще
        while len(emails) < count:
            local = random.choice(self.local_parts) + str(random.randint(1000, 9999))
            domain = random.choice(self.real_domains + self.fake_domains)
            email = f"{local}@{domain}"
            if email not in emails:
                emails.append(email)
        
        return emails[:count]

    def save_to_file(self, emails: List[str], filename: str) -> None:
        """Сохраняет email-адреса в файл"""
        with open(filename, 'w', encoding='utf-8') as file:
            for email in emails:
                file.write(email + '\n')

    def save_to_json(self, emails: List[str], filename: str) -> None:
        """Сохраняет email-адреса в JSON формате с метаданными"""
        data = {
            'metadata': {
                'total_count': len(emails),
                'real_domains_percentage': 60,
                'fake_domains_percentage': 40,
                'generated_at': '2024-12-10'
            },
            'emails': emails
        }
        
        with open(filename, 'w', encoding='utf-8') as file:
            json.dump(data, file, ensure_ascii=False, indent=2)


def main():
    """Основная функция генератора"""
    print("🔄 Генерация 1200 тестовых email-адресов...")
    
    generator = EmailGenerator()
    emails = generator.generate_emails(1200)
    
    # Сохраняем в разных форматах
    generator.save_to_file(emails, 'data/test_emails_1200.txt')
    generator.save_to_json(emails, 'data/test_emails_1200.json')
    
    # Создаем небольшую выборку для быстрого тестирования
    sample_emails = emails[:50]
    generator.save_to_file(sample_emails, 'data/test_emails_sample.txt')
    
    print(f"✅ Сгенерировано {len(emails)} email-адресов")
    print(f"📁 Полный список: data/test_emails_1200.txt")
    print(f"📁 JSON формат: data/test_emails_1200.json")
    print(f"📁 Выборка для теста: data/test_emails_sample.txt")
    
    # Показываем примеры
    print(f"\n📧 Примеры сгенерированных адресов:")
    for i, email in enumerate(sample_emails[:10], 1):
        print(f"{i:2d}. {email}")
    print("...")


if __name__ == "__main__":
    main()