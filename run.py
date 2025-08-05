#!/usr/bin/env python3
"""
Discord Koruma Botu - Çalıştırıcı Script
Bu script botu güvenli bir şekilde çalıştırır ve hataları yakalar.
"""

import sys
import traceback
import asyncio
from bot import bot

def main():
    """Ana fonksiyon - botu çalıştırır"""
    try:
        print("🛡️ Discord Koruma Botu başlatılıyor...")
        print("Bot durdurmak için Ctrl+C kullanın.")
        print("-" * 50)
        
        # Botu çalıştır
        bot.run()
        
    except KeyboardInterrupt:
        print("\n⏹️ Bot kullanıcı tarafından durduruldu.")
        
    except Exception as e:
        print(f"\n❌ Bot çalışırken hata oluştu: {e}")
        print("\n📋 Hata detayları:")
        traceback.print_exc()
        print("\n💡 Çözüm önerileri:")
        print("1. .env dosyasının doğru yapılandırıldığını kontrol edin")
        print("2. Bot token'ının geçerli olduğunu kontrol edin")
        print("3. Gerekli Python paketlerinin yüklü olduğunu kontrol edin")
        print("4. İnternet bağlantınızı kontrol edin")
        
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())