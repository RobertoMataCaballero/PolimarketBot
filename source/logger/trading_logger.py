"""
Trading Logger - Registra todas las operaciones de trading y balances
"""
import logging
import os
from datetime import datetime
from pathlib import Path

# Crear directorio de logs si no existe
log_dir = Path(__file__).parent.parent.parent / "logs"
log_dir.mkdir(exist_ok=True)

# Configurar logger específico para trading
trading_logger = logging.getLogger("trading")
trading_logger.setLevel(logging.INFO)

# Crear handler para archivo de trading
trading_file = log_dir / "trading.log"
trading_handler = logging.FileHandler(trading_file, encoding='utf-8')
trading_handler.setLevel(logging.INFO)

# Crear handler para consola
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)

# Formato para logs de trading
trading_formatter = logging.Formatter(
    '%(asctime)s - TRADING - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

trading_handler.setFormatter(trading_formatter)
console_handler.setFormatter(trading_formatter)

# Agregar handlers al logger
if not trading_logger.handlers:
    trading_logger.addHandler(trading_handler)
    trading_logger.addHandler(console_handler)

def log_buy(token_name: str, shares: int, price: float, total_cost: float, balance_after: float):
    """Registra una operación de compra"""
    trading_logger.info(f"💰 COMPRA - Token: {token_name} | Shares: {shares} | Precio: ${price:.3f} | Costo Total: ${total_cost:.2f} | Balance: ${balance_after:.2f}")

def log_sell(token_name: str, shares: int, price: float, total_earned: float, profit: float, balance_after: float):
    """Registra una operación de venta"""
    trading_logger.info(f"💸 VENTA - Token: {token_name} | Shares: {shares} | Precio: ${price:.3f} | Ganancia: ${total_earned:.2f} | Beneficio: ${profit:.2f} | Balance: ${balance_after:.2f}")

def log_balance(current_balance: float, total_invested: float, total_earned: float, net_profit: float):
    """Registra el balance actual"""
    trading_logger.info(f"📊 BALANCE - Actual: ${current_balance:.2f} | Invertido: ${total_invested:.2f} | Ganado: ${total_earned:.2f} | Beneficio Neto: ${net_profit:.2f}")

def log_market_scan(market_name: str, token_price: float, action: str):
    """Registra el escaneo de mercados"""
    trading_logger.info(f"🔍 ESCANEO - Mercado: {market_name} | Precio: ${token_price:.3f} | Acción: {action}")

def log_opportunity(token_name: str, current_price: float, buy_threshold: float, sell_threshold: float):
    """Registra oportunidades de trading"""
    trading_logger.info(f"🎯 OPORTUNIDAD - Token: {token_name} | Precio: ${current_price:.3f} | Umbral Compra: ${buy_threshold:.3f} | Umbral Venta: ${sell_threshold:.3f}")

def log_error(operation: str, error_msg: str):
    """Registra errores en operaciones"""
    trading_logger.error(f"❌ ERROR - Operación: {operation} | Error: {error_msg}")

def log_session_start():
    """Registra el inicio de una sesión de trading"""
    trading_logger.info("=" * 80)
    trading_logger.info(f"🚀 NUEVA SESIÓN DE TRADING INICIADA - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    trading_logger.info("=" * 80)

def log_session_end():
    """Registra el fin de una sesión de trading"""
    trading_logger.info("=" * 80)
    trading_logger.info(f"🛑 SESIÓN DE TRADING FINALIZADA - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    trading_logger.info("=" * 80)
