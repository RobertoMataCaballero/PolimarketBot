"""
Telegram Notifier - Sistema de notificaciones para trades del bot
Envía alertas cuando el bot hace compras o ventas
"""
import requests
import json
from datetime import datetime
from telegram_config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, NOTIFY_TRADES

class TelegramNotifier:
    def __init__(self):
        self.bot_token = TELEGRAM_BOT_TOKEN
        self.chat_id = TELEGRAM_CHAT_ID
        self.base_url = f"https://api.telegram.org/bot{self.bot_token}"
        
    def send_message(self, message: str):
        """Enviar mensaje a Telegram"""
        if not NOTIFY_TRADES or not self.chat_id:
            return False
            
        try:
            url = f"{self.base_url}/sendMessage"
            data = {
                "chat_id": self.chat_id,
                "text": message,
                "parse_mode": "HTML"
            }
            response = requests.post(url, data=data, timeout=10)
            return response.status_code == 200
        except Exception as e:
            print(f"❌ Error enviando mensaje Telegram: {e}")
            return False
    
    def get_chat_id_from_updates(self):
        """Obtener chat ID desde updates recientes"""
        try:
            url = f"{self.base_url}/getUpdates"
            response = requests.get(url, timeout=10)
            data = response.json()
            
            if data.get('ok') and data.get('result'):
                for update in reversed(data['result']):  # Último mensaje
                    if 'message' in update:
                        chat_id = str(update['message']['chat']['id'])
                        print(f"✅ Chat ID detectado: {chat_id}")
                        return chat_id
            return None
        except Exception as e:
            print(f"❌ Error obteniendo chat ID: {e}")
            return None
    
    def notify_trade(self, trade_type: str, token_name: str, shares: int, price: float, total: float, balance: float):
        """Notificar trade realizado"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        if trade_type.upper() == "BUY":
            emoji = "💰"
            action = "COMPRA"
        else:
            emoji = "💸"
            action = "VENTA"
            
        message = f"""
🤖 <b>BOT TRADE EJECUTADO</b> {emoji}

<b>{action}:</b> {token_name}
<b>Shares:</b> {shares}
<b>Precio:</b> ${price:.3f}
<b>Total:</b> ${total:.2f}
<b>Balance:</b> ${balance:.2f}

⏰ <b>Hora:</b> {timestamp}
        """.strip()
        
        return self.send_message(message)
    
    def notify_opportunity(self, market_type: str, token_name: str, price: float):
        """Notificar oportunidad detectada (opcional)"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        message = f"""
🎯 <b>OPORTUNIDAD DETECTADA</b>

<b>Mercado:</b> {market_type}
<b>Token:</b> {token_name}
<b>Precio:</b> ${price:.3f}

⏰ <b>Hora:</b> {timestamp}
        """.strip()
        
        return self.send_message(message)

# Instancia global del notificador
telegram_notifier = TelegramNotifier()
