"""
Trading Balance Manager - Maneja balances y estadísticas de trading
"""
from dataclasses import dataclass
from typing import Dict
import json
from pathlib import Path
from datetime import datetime

@dataclass
class TradingStats:
    """Estadísticas de trading"""
    total_operations: int = 0
    total_buys: int = 0
    total_sells: int = 0
    total_invested: float = 0.0
    total_earned: float = 0.0
    net_profit: float = 0.0
    win_rate: float = 0.0
    
    def update_profit(self):
        """Actualiza el beneficio neto"""
        self.net_profit = self.total_earned - self.total_invested
        
    def update_win_rate(self):
        """Actualiza la tasa de éxito"""
        if self.total_sells > 0:
            profitable_sells = self.total_sells if self.net_profit > 0 else 0
            self.win_rate = (profitable_sells / self.total_sells) * 100

class TradingBalanceManager:
    """Gestiona el balance y estadísticas de trading"""
    
    def __init__(self):
        self.stats = TradingStats()
        self.current_positions: Dict[str, Dict] = {}
        self.stats_file = Path(__file__).parent.parent.parent / "logs" / "trading_stats.json"
        self.load_stats()
    
    def record_buy(self, token_id: str, token_name: str, shares: int, price: float):
        """Registra una compra"""
        total_cost = shares * price
        
        # Actualizar estadísticas
        self.stats.total_operations += 1
        self.stats.total_buys += 1
        self.stats.total_invested += total_cost
        
        # Registrar posición
        self.current_positions[token_id] = {
            'token_name': token_name,
            'shares': shares,
            'buy_price': price,
            'total_cost': total_cost,
            'buy_time': str(datetime.now())
        }
        
        self.stats.update_profit()
        self.save_stats()
        
        return total_cost
    
    def record_sell(self, token_id: str, shares: int, price: float):
        """Registra una venta"""
        if token_id not in self.current_positions:
            return 0, 0  # No hay posición para vender
        
        position = self.current_positions[token_id]
        total_earned = shares * price
        profit = total_earned - position['total_cost']
        
        # Actualizar estadísticas
        self.stats.total_operations += 1
        self.stats.total_sells += 1
        self.stats.total_earned += total_earned
        
        # Remover posición
        del self.current_positions[token_id]
        
        self.stats.update_profit()
        self.stats.update_win_rate()
        self.save_stats()
        
        return total_earned, profit
    
    def get_current_balance(self):
        """Obtiene el balance actual"""
        return self.stats.net_profit
    
    def get_stats_summary(self):
        """Obtiene un resumen de estadísticas"""
        return {
            'total_operations': self.stats.total_operations,
            'total_buys': self.stats.total_buys,
            'total_sells': self.stats.total_sells,
            'total_invested': round(self.stats.total_invested, 2),
            'total_earned': round(self.stats.total_earned, 2),
            'net_profit': round(self.stats.net_profit, 2),
            'win_rate': round(self.stats.win_rate, 1),
            'active_positions': len(self.current_positions)
        }
    
    def save_stats(self):
        """Guarda estadísticas en archivo JSON"""
        try:
            data = {
                'stats': self.stats.__dict__,
                'positions': self.current_positions,
                'last_updated': str(datetime.now())
            }
            with open(self.stats_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error guardando estadísticas: {e}")
    
    def load_stats(self):
        """Carga estadísticas desde archivo JSON"""
        try:
            if self.stats_file.exists():
                with open(self.stats_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                # Cargar estadísticas
                stats_data = data.get('stats', {})
                for key, value in stats_data.items():
                    if hasattr(self.stats, key):
                        setattr(self.stats, key, value)
                
                # Cargar posiciones activas
                self.current_positions = data.get('positions', {})
                
        except Exception as e:
            print(f"Error cargando estadísticas: {e}")

# Instancia global del manager
trading_balance = TradingBalanceManager()
