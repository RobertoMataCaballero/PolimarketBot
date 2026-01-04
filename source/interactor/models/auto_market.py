import time
from typing import final
import concurrent.futures
import requests
import re
import pytz
import json
import os
from datetime import datetime, timedelta

from py_clob_client.clob_types import OrderType, OrderArgs
from py_clob_client.order_builder.constants import BUY, SELL

from source.config.debug import is_test
from source.dates.et_timezone import ETDateUtils
from source.logger.logger import logger
from source.logger.trading_logger import log_buy, log_sell, log_balance, log_market_scan, log_opportunity, log_error
from source.logger.trading_balance import trading_balance
from source.polymarket.clients.OrderClient import OrderClientProtocol, OrderClient
from source.polymarket.clients.TokenClient import TokenClientProtocol, TokenClient
from source.polymarket.constants import WINNER_PRICE
from source.polymarket.models.market import Market
from source.polymarket.models.token import Token
from source.polymarket.type_alias import TokenId, TokenPrice


class AutoMarket:
    def __init__(
            self,
            market: Market,
            token_client: TokenClientProtocol = TokenClient(),
            order_client: OrderClientProtocol = OrderClient(),
            et_date_utils: ETDateUtils = ETDateUtils()
    ):
        self.market = market
        self.autosell_price: TokenPrice = 0.50  # Precio objetivo mínimo para activar trailing
        self.stop_loss_price: TokenPrice = 0.25  # Stop-loss conservador de emergencia
        self.shares: dict[str, int] = {}
        for token in market.tokens:
            self.shares[token.token_id] = 0
        self.token_client = token_client
        self.order_client = order_client
        self.et_date_utils = et_date_utils
        
        # NUEVO: Sistema de Trailing Stop
        self.highest_prices: dict[str, float] = {}  # Precio máximo alcanzado por token
        self.trailing_stop_percentage: float = 0.10  # 10% de caída desde máximo
        self.trailing_active: dict[str, bool] = {}  # Si trailing está activo por token
        
        # Sistema de tracking para entradas de posiciones
        self.entry_prices = {}  # Guardar precios de entrada por token
        
        # NUEVO: Sistema anti-tendencias bajistas prolongadas
        self.last_purchase_time = {}  # Timestamp de última compra por token
        self.trend_purchase_lock = {}  # Bloqueo por tendencia bajista prolongada
        
        # 🛠️ NUEVO: SISTEMA DE GESTIÓN DE CONECTIVIDAD
        self.last_successful_connection = datetime.now()
        self.connection_failures = 0
        self.max_connection_failures = 5
        self.connection_pause_duration = 300  # 5 minutos de pausa tras fallos
        self.last_connection_error = None
        self.reconnection_validation_required = False
        self.bot_state_file = "bot_state.json"
        self.is_paused_for_reconnection = False
        
        # 🛠️ NUEVO: SISTEMA DE STOP LOSS MEJORADO
        self.high_volatility_mode = False
        self.volatility_threshold = 0.15  # 15% cambio en 30 min = alta volatilidad
        self.aggressive_stop_loss_percentage = 0.05  # 5% en alta volatilidad
        self.normal_stop_loss_percentage = 0.10  # 10% en condiciones normales
        self.minimum_trailing_stop = 0.02  # $0.02 mínimo para trailing stop
        self.last_price_validation = {}  # Validación de precios antes de vender
        self.price_validation_samples = 3  # Muestras para validar precio
        
        # 🛠️ NUEVO: SISTEMA DE PROTECCIONES DE RIESGO
        self.daily_loss_limit = 5.0  # $5 máximo de pérdida diaria
        self.daily_losses = 0.0  # Pérdidas acumuladas del día
        self.last_reset_date = datetime.now().date()  # Fecha del último reset
        self.consecutive_losses = 0  # Pérdidas consecutivas
        self.max_consecutive_losses = 5  # Pausa tras 5 pérdidas seguidas
        self.is_paused_for_losses = False  # Pausa por pérdidas excesivas
        self.extreme_volatility_threshold = 0.25  # 25% = volatilidad extrema
        self.price_sanity_min = 0.01  # Precio mínimo razonable ($0.01)
        self.price_sanity_max = 0.99  # Precio máximo razonable ($0.99)
        self.volatility_pause_duration = 1800  # 30 min pausa por volatilidad extrema
        self.last_volatility_pause = None
        
        # 🛠️ NUEVA FUNCIONALIDAD: Cargar estado previo al inicializar
        try:
            if self.load_bot_state():
                logger.info("🔄 Estado previo cargado exitosamente")
                # Marcar que se requiere validación tras cargar estado
                self.reconnection_validation_required = True
            else:
                logger.info("📂 Iniciando con estado limpio")
        except Exception as e:
            logger.warning(f"⚠️ Error cargando estado previo: {e}")
            logger.info("📂 Continuando con estado limpio")

    def _log_no_trading_reason(self, timestamp, reason):
        """Log específico para razones por las que no se tradea"""
        try:
            # Convertir timestamp a CET para logs consistentes
            if timestamp.tzinfo is None:
                # Si no tiene zona horaria, usar CET
                cet = pytz.timezone('Europe/Madrid')
                timestamp_cet = cet.localize(timestamp)
            else:
                # Si ya tiene zona horaria, convertir a CET
                cet = pytz.timezone('Europe/Madrid')
                timestamp_cet = timestamp.astimezone(cet)
            
            with open("logs/no_trading.log", "a", encoding="utf-8") as f:
                f.write(f"{timestamp_cet.strftime('%Y-%m-%d %H:%M:%S CET')} - NO TRADING - {reason}\n")
        except Exception as e:
            logger.error(f"Error escribiendo no_trading.log: {e}")

    def _log_trading_decision(self, timestamp, decision, reason, analysis_data=None):
        """Log detallado del proceso completo de decisión de trading"""
        try:
            # Convertir timestamp a CET para logs consistentes
            if timestamp.tzinfo is None:
                # Si no tiene zona horaria, usar CET
                cet = pytz.timezone('Europe/Madrid')
                timestamp_cet = cet.localize(timestamp)
            else:
                # Si ya tiene zona horaria, convertir a CET
                cet = pytz.timezone('Europe/Madrid')
                timestamp_cet = timestamp.astimezone(cet)
            
            with open("logs/trading_decisions.log", "a", encoding="utf-8") as f:
                f.write(f"\n{timestamp_cet.strftime('%Y-%m-%d %H:%M:%S CET')} - DECISIÓN: {decision}\n")
                f.write(f"RAZÓN: {reason}\n")
                
                if analysis_data:
                    f.write("--- ANÁLISIS DETALLADO ---\n")
                    f.write(f"Token: {analysis_data.get('token', 'N/A')}\n")
                    f.write(f"Precio: ${analysis_data.get('price', 0):.3f}\n")
                    f.write(f"Tendencia BTC: {analysis_data.get('btc_trend', 'N/A')}\n")
                    f.write(f"RSI: {analysis_data.get('rsi', 0):.1f}\n")
                    f.write(f"Soporte/Resistencia: {analysis_data.get('support_resistance', 'N/A')}\n")
                    f.write(f"Momentum: {analysis_data.get('momentum', 0)*100:.2f}%\n")
                    f.write(f"Señales de compra: {analysis_data.get('buy_signals', 0)}/{analysis_data.get('total_signals', 0)}\n")
                    f.write(f"Confianza obtenida: {analysis_data.get('confidence', 0)*100:.1f}%\n")
                    f.write(f"Umbral requerido: {analysis_data.get('threshold', 0)*100:.1f}%\n")
                    f.write(f"Tipo de mercado: {analysis_data.get('market_type', 'N/A')}\n")
                    f.write(f"Confianza del mercado: {analysis_data.get('market_confidence', 0)*100:.1f}%\n")
                
                f.write("="*50 + "\n")
        except Exception as e:
            logger.error(f"Error escribiendo trading_decisions.log: {e}")

    def _log_trade_executed(self, trade_type, token_name, shares, price, total_amount):
        """Log específico para trades REALMENTE EJECUTADOS - Solo los que se realizaron con éxito"""
        try:
            # Usar hora CET para consistencia
            cet = pytz.timezone('Europe/Madrid')
            timestamp_cet = datetime.now(cet)
            
            with open("logs/trades_realizados.log", "a", encoding="utf-8") as f:
                f.write(f"{timestamp_cet.strftime('%Y-%m-%d %H:%M:%S CET')} - {trade_type.upper()}\n")
                f.write(f"Token: {token_name}\n")
                f.write(f"Shares: {shares}\n")
                f.write(f"Precio: ${price:.3f}\n")
                f.write(f"Total: ${total_amount:.2f}\n")
                f.write("-" * 40 + "\n")
                
        except Exception as e:
            logger.error(f"Error escribiendo trades_realizados.log: {e}")

    # 🛠️ NUEVAS FUNCIONES DE GESTIÓN DE CONECTIVIDAD
    
    @final
    def save_bot_state(self):
        """Guardar estado completo del bot para recuperación tras desconexiones"""
        try:
            # 🛠️ ESTADO COMPLETO MEJORADO
            state = {
                'timestamp': datetime.now().isoformat(),
                'market_info': {
                    'market_id': getattr(self.market, 'id', None),
                    'market_name': getattr(self.market, 'name', None),
                    'market_closed': getattr(self.market, 'closed', False)
                },
                'trading_state': {
                    'shares': self.shares,
                    'entry_prices': self.entry_prices,
                    'highest_prices': self.highest_prices,
                    'trailing_active': getattr(self, 'trailing_active', {}),
                    'last_purchase_time': {k: v.isoformat() if isinstance(v, datetime) else v 
                                         for k, v in self.last_purchase_time.items()},
                    'trend_purchase_lock': {k: v.isoformat() if isinstance(v, datetime) else v 
                                          for k, v in self.trend_purchase_lock.items()}
                },
                'connectivity_state': {
                    'last_successful_connection': self.last_successful_connection.isoformat(),
                    'connection_failures': self.connection_failures,
                    'is_paused_for_reconnection': self.is_paused_for_reconnection
                },
                'risk_state': {
                    'daily_losses': self.daily_losses,
                    'last_reset_date': self.last_reset_date.isoformat(),
                    'consecutive_losses': self.consecutive_losses,
                    'is_paused_for_losses': self.is_paused_for_losses,
                    'last_volatility_pause': self.last_volatility_pause.isoformat() if self.last_volatility_pause else None
                },
                'stop_loss_state': {
                    'high_volatility_mode': self.high_volatility_mode,
                    'last_price_validation': self.last_price_validation
                }
            }
            
            # Crear backup del estado anterior
            backup_file = f"{self.bot_state_file}.backup"
            if os.path.exists(self.bot_state_file):
                import shutil
                shutil.copy2(self.bot_state_file, backup_file)
            
            # Guardar nuevo estado
            with open(self.bot_state_file, 'w', encoding='utf-8') as f:
                json.dump(state, f, indent=2)
                
            logger.debug(f"✅ Estado completo del bot guardado en {self.bot_state_file}")
            
        except Exception as e:
            logger.warning(f"⚠️ Error guardando estado del bot: {e}")
    
    @final
    def load_bot_state(self):
        """Cargar estado completo del bot tras reconexión"""
        try:
            if not os.path.exists(self.bot_state_file):
                logger.info("📂 No hay estado previo guardado - iniciando estado limpio")
                return False
                
            with open(self.bot_state_file, 'r', encoding='utf-8') as f:
                state = json.load(f)
            
            # Verificar que el estado no sea muy antiguo (más de 6 horas)
            saved_time = datetime.fromisoformat(state['timestamp'])
            age_hours = (datetime.now() - saved_time).total_seconds() / 3600
            
            if age_hours > 6:
                logger.warning(f"⚠️ Estado muy antiguo ({age_hours:.1f}h), ignorando y creando backup")
                backup_old_file = f"{self.bot_state_file}.old"
                import shutil
                shutil.copy2(self.bot_state_file, backup_old_file)
                return False
            
            # 🛠️ RESTAURAR ESTADO COMPLETO MEJORADO
            
            # Estado de trading
            trading_state = state.get('trading_state', {})
            self.shares = trading_state.get('shares', {})
            self.entry_prices = trading_state.get('entry_prices', {})
            self.highest_prices = trading_state.get('highest_prices', {})
            if hasattr(self, 'trailing_active'):
                self.trailing_active = trading_state.get('trailing_active', {})
            
            # Restaurar timestamps de trading
            for k, v in trading_state.get('last_purchase_time', {}).items():
                if isinstance(v, str):
                    self.last_purchase_time[k] = datetime.fromisoformat(v)
                    
            for k, v in trading_state.get('trend_purchase_lock', {}).items():
                if isinstance(v, str):
                    self.trend_purchase_lock[k] = datetime.fromisoformat(v)
            
            # Estado de conectividad
            connectivity_state = state.get('connectivity_state', {})
            self.last_successful_connection = datetime.fromisoformat(
                connectivity_state.get('last_successful_connection', datetime.now().isoformat())
            )
            self.connection_failures = connectivity_state.get('connection_failures', 0)
            self.is_paused_for_reconnection = connectivity_state.get('is_paused_for_reconnection', False)
            
            # Estado de riesgo
            risk_state = state.get('risk_state', {})
            self.daily_losses = risk_state.get('daily_losses', 0.0)
            self.last_reset_date = datetime.fromisoformat(
                risk_state.get('last_reset_date', datetime.now().date().isoformat())
            ).date()
            self.consecutive_losses = risk_state.get('consecutive_losses', 0)
            self.is_paused_for_losses = risk_state.get('is_paused_for_losses', False)
            
            if risk_state.get('last_volatility_pause'):
                self.last_volatility_pause = datetime.fromisoformat(risk_state['last_volatility_pause'])
            
            # Estado de stop loss
            stop_loss_state = state.get('stop_loss_state', {})
            self.high_volatility_mode = stop_loss_state.get('high_volatility_mode', False)
            self.last_price_validation = stop_loss_state.get('last_price_validation', {})
            
            logger.info(f"✅ Estado completo del bot restaurado desde {saved_time}")
            logger.info(f"📊 Posiciones recuperadas: {len(self.shares)} tokens")
            logger.info(f"💰 Pérdidas del día: ${self.daily_losses:.2f}")
            logger.info(f"🔢 Pérdidas consecutivas: {self.consecutive_losses}")
            logger.info(f"⏸️ Pausas activas: conectividad={self.is_paused_for_reconnection}, riesgo={self.is_paused_for_losses}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Error cargando estado del bot: {e}")
            return False
    
    @final
    def detect_long_disconnection(self):
        """Detectar si hubo una desconexión larga que requiere validación"""
        time_since_last_success = (datetime.now() - self.last_successful_connection).total_seconds()
        
        # Considerar desconexión larga si >10 minutos sin conexión exitosa
        if time_since_last_success > 600:  # 10 minutos
            logger.warning(f"🔍 DESCONEXIÓN LARGA DETECTADA: {time_since_last_success/60:.1f} minutos")
            logger.warning(f"⚠️ Última conexión exitosa: {self.last_successful_connection}")
            self.reconnection_validation_required = True
            return True
        
        return False
    
    @final
    def validate_state_after_reconnection(self):
        """Validar estado completo del bot tras reconexión y decidir si puede operar de forma segura"""
        try:
            logger.info("🔍 VALIDANDO ESTADO COMPLETO TRAS RECONEXIÓN...")
            
            # 1. 🛠️ NUEVA VALIDACIÓN: Verificar conexión con Polymarket
            try:
                self.sync_shares_with_polymarket()
                logger.info("✅ Sincronización con Polymarket exitosa")
            except Exception as e:
                logger.error(f"❌ FALLO EN SINCRONIZACIÓN: {e}")
                return False
            
            # 2. 🛠️ NUEVA VALIDACIÓN: Verificar precios actuales
            current_prices_valid = True
            price_discrepancies = 0
            
            for token in self.market.tokens:
                try:
                    current_price = self.get_price(token.token_id)
                    
                    # Verificar precio en rango válido
                    if not self.verify_price_sanity(token):
                        current_prices_valid = False
                        logger.error(f"❌ Precio fuera de rango para {token.name}: ${current_price}")
                        break
                    
                    # Detectar cambios extremos de precio vs último conocido
                    if token.token_id in self.last_price_validation:
                        last_known = self.last_price_validation[token.token_id]
                        price_change = abs(current_price - last_known) / last_known
                        if price_change > 0.3:  # 30% cambio = sospechoso
                            price_discrepancies += 1
                            logger.warning(f"⚠️ GRAN CAMBIO DE PRECIO: {token.name} ${last_known:.3f} → ${current_price:.3f} ({price_change:.1%})")
                    
                except Exception as e:
                    current_prices_valid = False
                    logger.error(f"❌ Error obteniendo precio de {token.name}: {e}")
                    break
            
            if not current_prices_valid:
                logger.error("❌ VALIDACIÓN FALLIDA: No se pueden obtener precios válidos")
                return False
            
            if price_discrepancies > 0:
                logger.warning(f"⚠️ {price_discrepancies} tokens con cambios extremos de precio")
            
            # 3. 🛠️ NUEVA VALIDACIÓN: Verificar posiciones vs estado de Polymarket
            position_mismatches = 0
            positions_at_risk = 0
            total_potential_loss = 0.0
            
            for token in self.market.tokens:
                local_shares = self.shares.get(token.token_id, 0)
                
                if local_shares > 0:
                    current_price = self.get_price(token.token_id)
                    entry_price = self.entry_prices.get(token.token_id, current_price)
                    
                    # Calcular pérdida potencial actual
                    potential_loss = (entry_price - current_price) * local_shares
                    loss_percentage = (entry_price - current_price) / entry_price if entry_price > 0 else 0
                    
                    total_potential_loss += potential_loss if potential_loss > 0 else 0
                    
                    logger.info(f"📊 POSICIÓN {token.name}:")
                    logger.info(f"   Shares: {local_shares} | Entrada: ${entry_price:.3f} | Actual: ${current_price:.3f}")
                    logger.info(f"   P&L: ${potential_loss:.2f} ({loss_percentage*100:.1f}%)")
                    
                    # Detectar posiciones en alto riesgo
                    if loss_percentage > 0.25:  # 25% pérdida = alto riesgo
                        positions_at_risk += 1
                        logger.error(f"🚨 POSICIÓN EN ALTO RIESGO: {token.name} con pérdida del {loss_percentage*100:.1f}%")
                    elif loss_percentage > 0.15:  # 15% pérdida = riesgo moderado
                        logger.warning(f"⚠️ POSICIÓN EN RIESGO: {token.name} con pérdida del {loss_percentage*100:.1f}%")
            
            # 4. 🛠️ NUEVA VALIDACIÓN: Verificar límites de riesgo diario
            if total_potential_loss > self.daily_loss_limit * 0.8:  # 80% del límite diario
                logger.error(f"🚨 PÉRDIDA POTENCIAL ALTA: ${total_potential_loss:.2f} (límite: ${self.daily_loss_limit:.2f})")
                logger.error(f"⚠️ Se recomienda revisión manual")
            
            # 5. 🛠️ NUEVA VALIDACIÓN: Decidir si puede operar automáticamente
            validation_score = 0
            
            # Penalizar por posiciones en riesgo
            validation_score -= positions_at_risk * 20
            
            # Penalizar por discrepancias de precio
            validation_score -= price_discrepancies * 10
            
            # Penalizar por pérdida potencial alta
            if total_potential_loss > self.daily_loss_limit * 0.5:
                validation_score -= 30
            
            # Bonificar por estado limpio
            if positions_at_risk == 0 and price_discrepancies == 0:
                validation_score += 50
            
            # 6. Decidir si continuar operando
            can_operate = validation_score >= 0
            
            if not can_operate:
                logger.error(f"❌ VALIDACIÓN FALLIDA: Score={validation_score}")
                logger.error(f"🛑 Bot PAUSADO por seguridad - revisión manual requerida")
                logger.error(f"   Posiciones en riesgo: {positions_at_risk}")
                logger.error(f"   Discrepancias de precio: {price_discrepancies}")
                logger.error(f"   Pérdida potencial: ${total_potential_loss:.2f}")
                return False
            
            # 7. Actualizar estado tras validación exitosa
            self.last_successful_connection = datetime.now()
            self.connection_failures = 0
            self.reconnection_validation_required = False
            self.is_paused_for_reconnection = False
            
            logger.info("✅ VALIDACIÓN COMPLETA EXITOSA: Bot puede operar de forma segura")
            logger.info(f"📊 Score de validación: {validation_score}")
            logger.info(f"💰 Pérdida potencial total: ${total_potential_loss:.2f}")
            
            # 8. Guardar estado actualizado
            self.save_bot_state()
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Error crítico en validación tras reconexión: {e}")
            logger.error(f"🛑 PAUSA OBLIGATORIA por error de validación")
            return False
    
    @final
    def handle_connection_error(self, error_msg, error_type="GENERIC"):
        """Manejar errores de conectividad de forma inteligente"""
        self.connection_failures += 1
        self.last_connection_error = error_msg
        
        logger.error(f"🔴 ERROR DE CONECTIVIDAD #{self.connection_failures}: {error_msg}")
        
        # Si es el primer error, solo advertir
        if self.connection_failures == 1:
            logger.warning(f"⚠️ Primer error de conexión, continuando...")
            return False  # No pausar aún
        
        # Si hay errores consecutivos, empezar a tomar medidas
        if self.connection_failures >= 3:
            logger.error(f"🚨 {self.connection_failures} ERRORES CONSECUTIVOS")
            
            # Detectar si es una desconexión larga
            if self.detect_long_disconnection():
                logger.error(f"🔴 DESCONEXIÓN LARGA DETECTADA - PAUSANDO BOT")
                self.is_paused_for_reconnection = True
                self.reconnection_validation_required = True
                
                # Guardar estado antes de pausar
                self.save_bot_state()
                
                return True  # Pausar bot
        
        # Si llegamos al máximo de errores, pausar obligatoriamente
        if self.connection_failures >= self.max_connection_failures:
            logger.critical(f"🚨 MÁXIMO DE ERRORES ALCANZADO ({self.max_connection_failures})")
            logger.critical(f"⏸️ PAUSANDO BOT POR {self.connection_pause_duration/60:.1f} MINUTOS")
            
            self.is_paused_for_reconnection = True
            self.reconnection_validation_required = True
            self.save_bot_state()
            
            return True  # Pausar bot
        
        return False  # Continuar operando
    
    @final
    def should_pause_for_connectivity(self):
        """Verificar si el bot debe pausarse por problemas de conectividad"""
        
        # Si está marcado para pausa por reconexión
        if self.is_paused_for_reconnection:
            
            # Verificar si ha pasado suficiente tiempo para intentar reconectar
            time_since_last_error = (datetime.now() - self.last_successful_connection).total_seconds()
            
            if time_since_last_error < self.connection_pause_duration:
                remaining = self.connection_pause_duration - time_since_last_error
                logger.info(f"⏸️ BOT PAUSADO - Reconexión en {remaining/60:.1f} minutos")
                return True
            
            # Ha pasado suficiente tiempo, intentar validar reconexión
            logger.info(f"🔄 INTENTANDO RECONEXIÓN TRAS PAUSA...")
            
            try:
                # Intentar operación básica para verificar conectividad
                for token in self.market.tokens:
                    test_price = self.get_price(token.token_id)
                    if test_price <= 0:
                        raise Exception(f"Precio inválido: {test_price}")
                    break  # Solo necesitamos probar uno
                
                # Si llegamos aquí, la conexión funciona
                logger.info(f"✅ CONEXIÓN RESTAURADA - Validando estado...")
                
                if self.validate_state_after_reconnection():
                    logger.info(f"🚀 BOT REACTIVADO TRAS VALIDACIÓN EXITOSA")
                    return False  # No pausar, continuar operando
                else:
                    logger.error(f"❌ VALIDACIÓN FALLIDA - Manteniendo pausa")
                    return True  # Mantener pausa
                    
            except Exception as e:
                logger.error(f"❌ RECONEXIÓN FALLIDA: {e}")
                # Resetear tiempo para intentar de nuevo más tarde
                self.last_successful_connection = datetime.now() - timedelta(seconds=self.connection_pause_duration - 60)
                return True  # Mantener pausa
        
        return False  # No pausar

    @final
    def is_trading_hours(self):
        """Verificar si estamos en horarios premium de alta volatilidad (CET - España) - SOLO MERCADOS HORARIOS"""
        
        # DETECTAR TIPO DE MERCADO por duración
        market_duration_hours = self.get_market_duration_hours()
        
        # BLOQUEAR MERCADOS DIARIOS/LARGOS COMPLETAMENTE
        if market_duration_hours > 2:
            logger.debug(f"🔒 MERCADO DIARIO/LARGO ({market_duration_hours:.1f}h) - BLOQUEADO (solo mercados horarios permitidos)")
            logger.info(f"🚫 FILTRO SEGURIDAD: Bloqueando mercado >2h - Duración: {market_duration_hours:.1f}h")
            return False
        
        # MERCADOS HORARIOS/CORTOS (≤12h): Solo horarios premium
        # USAR HORA CET EXPLÍCITAMENTE
        cet = pytz.timezone('Europe/Madrid')  # CET/CEST según la época del año
        now_cet = datetime.now(cet)
        
        hour = now_cet.hour
        minute = now_cet.minute
        time_decimal = hour + minute / 60.0
        
        # LOG DETALLADO para debugging - MOSTRAR TODAS LAS HORAS
        local_now = datetime.now()
        logger.info(f"🕐 DEBUG HORARIOS - Local: {local_now.hour:02d}:{local_now.minute:02d} | CET: {hour:02d}:{minute:02d} | time_decimal: {time_decimal:.2f}")
        
        # HORARIOS PREMIUM EN CET (España):
        
        # 1. MAÑANA EUROPA: 09:00 - 12:00 CET
        morning_session = 9 <= time_decimal <= 12
        
        # 2. APERTURA USA: 15:30 - 18:00 CET (cuando Wall Street abre - máxima volatilidad)
        usa_opening = 15.5 <= time_decimal <= 18
        
        # 3. NOCHE ACTIVA: 22:00 - 02:00 CET (trading nocturno + Asia)
        # IMPORTANTE: Verificar correctamente el cruce de medianoche
        night_session = (time_decimal >= 22) or (time_decimal <= 2)
        
        # LOG DETALLADO DE CADA SESIÓN
        logger.info(f"🔍 VERIFICACIÓN SESIONES CET {hour:02d}:{minute:02d}:")
        logger.info(f"   📅 MAÑANA (09:00-12:00): {morning_session} (time_decimal={time_decimal:.2f}, rango: 9.0-12.0)")
        logger.info(f"   🇺🇸 USA (15:30-18:00): {usa_opening} (time_decimal={time_decimal:.2f}, rango: 15.5-18.0)")
        logger.info(f"   🌙 NOCHE (22:00-02:00): {night_session} (time_decimal={time_decimal:.2f}, rango: >=22.0 or <=2.0)")
        
        is_premium = morning_session or usa_opening or night_session
        
        if is_premium:
            # Trading habilitado durante toda la ventana premium
            if morning_session:
                session_name = "MAÑANA EUROPA"
            elif usa_opening:
                session_name = "APERTURA USA"
            else:
                session_name = "NOCHE ACTIVA"
            
            logger.info(f"✅ MERCADO HORARIO - VENTANA PREMIUM ACTIVA: {session_name} ({hour:02d}:{minute:02d} CET)")
            return True
        else:
            logger.info(f"⏸️ MERCADO HORARIO - FUERA DE HORARIO PREMIUM ({hour:02d}:{minute:02d} CET)")
            logger.info(f"   ❌ Ninguna sesión activa: mañana={morning_session}, usa={usa_opening}, noche={night_session}")
            return False

    @final
    def get_market_duration_hours(self):
        """Calcular cuántas horas le quedan al mercado para cerrar"""
        try:
            # Si el mercado ya está cerrado
            if self.market.closed:
                return 0
            
            # Intentar obtener la hora de cierre del mercado
            if hasattr(self.market, 'end_time') and self.market.end_time:
                end_time = self.market.end_time
                now = datetime.now()
                if isinstance(end_time, str):
                    # Parsear string de fecha si es necesario
                    from dateutil import parser
                    end_time = parser.parse(end_time)
                
                time_remaining = end_time - now
                hours_remaining = time_remaining.total_seconds() / 3600
                logger.debug(f"⏰ Duración calculada del mercado: {hours_remaining:.1f} horas restantes")
                return max(0, hours_remaining)
            
            # Verificar otros atributos comunes del mercado
            if hasattr(self.market, 'endDate') and self.market.endDate:
                end_time = self.market.endDate
                now = datetime.now()
                if isinstance(end_time, str):
                    from dateutil import parser
                    end_time = parser.parse(end_time)
                
                time_remaining = end_time - now
                hours_remaining = time_remaining.total_seconds() / 3600
                logger.debug(f"⏰ Duración calculada (endDate): {hours_remaining:.1f} horas restantes")
                return max(0, hours_remaining)
            
            # Heurística basada en el título del mercado
            title = ""
            if hasattr(self.market, 'title'):
                title = str(self.market.title)
            elif hasattr(self.market, 'name'):
                title = str(self.market.name)
            elif hasattr(self.market, 'description'):
                title = str(self.market.description)
            
            if title:
                title_lower = title.lower()
                logger.debug(f"📝 Analizando título del mercado: '{title}'")
                
                # DETECTAR MERCADOS DIARIOS (MUCHO MÁS ESTRICTO) - BLOQUEAR AGRESIVAMENTE
                daily_keywords = [
                    'daily', 'today', 'end of day', 'close of day', 'month',
                    'july', 'september', 'october', 'november', 'december',
                    'day close', 'eod', 'end-of-day'
                ]
                
                # DETECTAR PATRONES DE FECHA ESPECÍFICOS con regex - PERO EXCLUIR HORARIOS
                import re
                date_patterns = [
                    r'on (january|february|march|april|may|june|july|august|september|october|november|december) \d+\?',  # "on August 9?" - SIN HORA
                    r'(january|february|march|april|may|june|july|august|september|october|november|december) \d+ close',  # "August 9 close"
                    r'\d+/(0?[1-9]|1[0-2])/(20\d{2})',  # Fechas formato MM/DD/YYYY
                    r'\d{4}-\d{2}-\d{2}',  # Fechas formato YYYY-MM-DD
                ]
                
                # PRIMERO: Detectar mercados HORARIOS específicos (ALTA PRIORIDAD)
                hourly_indicators = [
                    r'\d+am et', r'\d+pm et',  # "6AM ET", "5PM ET"
                    r'\d+:\d+am et', r'\d+:\d+pm et',  # "6:30AM ET", "5:45PM ET"
                    'hour', 'hourly', 'next hour', 'by the hour', 'within hour', '1h', '2h', '3h'
                ]
                
                # Verificar si es HORARIO (prioridad máxima)
                is_hourly = any(re.search(pattern, title_lower) for pattern in hourly_indicators)
                if is_hourly:
                    logger.info(f"✅ Mercado HORARIO detectado por título: '{title}'")
                    return 1  # PERMITIR - Es horario
                
                # SEGUNDO: Si no es horario, verificar si es diario
                # Verificar palabras clave diarias
                is_daily_by_keywords = any(word in title_lower for word in daily_keywords)
                
                # Verificar patrones de fecha (solo si NO es horario)
                is_daily_by_pattern = any(re.search(pattern, title_lower) for pattern in date_patterns)
                
                if is_daily_by_keywords or is_daily_by_pattern:
                    logger.info(f"🔒 Mercado DIARIO detectado por título: '{title}'")
                    logger.info(f"   ✅ Keywords: {is_daily_by_keywords} | Patterns: {is_daily_by_pattern}")
                    logger.info(f"🚫 RETORNANDO 24h PARA BLOQUEAR MERCADO DIARIO")
                    return 24  # BLOQUEAR - Es diario
                
                # TERCERO: Si no es ni horario ni diario claro, analizar duración real si está disponible
                logger.info(f"⚠️ Mercado ambiguo - no es claramente horario ni diario: '{title}'")
                logger.info(f"🔍 Intentando detectar duración real del mercado...")
                
                # Si llegamos aquí, no pudimos clasificarlo claramente
                # Por seguridad, asumir que es diario para evitar trades erróneos
                logger.warning(f"� MERCADO AMBIGUO BLOQUEADO: '{title}' - Asumiendo diario por seguridad")
                return 24  # BLOQUEAR por seguridad
            
            # Si no hay título o no es claro, BLOQUEAR POR SEGURIDAD
            logger.warning(f"⚠️ No se pudo determinar tipo de mercado. Título: '{title}'")
            
            # CAMBIO CRÍTICO: Por defecto asumir DIARIO para BLOQUEAR
            # Es mejor perder oportunidades que hacer trades erróneos en mercados diarios
            logger.error(f"🚫 BLOQUEANDO mercado por seguridad - No se pudo confirmar que sea HORARIO")
            logger.error(f"🚫 Título ambiguo: '{title}' - Asumiendo DIARIO para prevenir pérdidas")
            return 24  # BLOQUEAR - Asumir que es diario para máxima seguridad
            
        except Exception as e:
            logger.error(f"Error calculando duración del mercado: {e}, BLOQUEANDO por seguridad")
            logger.error(f"🚫 Error en análisis de mercado - Asumiendo DIARIO para prevenir pérdidas")
            return 24  # BLOQUEAR - En caso de error, asumir diario por máxima seguridad

    def __eq__(self, other):
        return self.market == other.market

    def __str__(self):
        return f"{self.market}"

    @final
    def get_btc_price_history(self, hours=12):
        """Obtener histórico de precios de Bitcoin de las últimas horas"""
        try:
            # API pública de CoinGecko - Sin especificar interval para evitar error 401
            end_time = datetime.now()
            start_time = end_time - timedelta(hours=hours)
            
            # CoinGecko API - últimos días para obtener datos automáticos
            days = max(1, hours // 24 + 1)  # Calcular días necesarios
            url = "https://api.coingecko.com/api/v3/coins/bitcoin/market_chart"
            params = {
                'vs_currency': 'usd',
                'days': str(days)  # Sin interval - datos automáticos
            }
            
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                prices = [price[1] for price in data['prices']]  # Solo los precios
                
                # Asegurar que devolvemos al menos 8 puntos para análisis
                min_points = max(8, hours // 3)  # Al menos 8, o 1/3 de las horas pedidas
                if len(prices) >= min_points:
                    # Tomar muestra representativa pero suficiente
                    step = max(1, len(prices) // min_points)
                    sampled_prices = prices[::step][-min_points:]
                    # Si aún no tenemos suficientes, tomar los últimos disponibles
                    if len(sampled_prices) < 8:
                        sampled_prices = prices[-8:]
                    logger.debug(f"📊 Datos BTC obtenidos: {len(sampled_prices)} puntos")
                    return sampled_prices
                elif len(prices) >= 8:
                    logger.debug(f"📊 Datos BTC (últimos 8): {len(prices[-8:])} puntos")
                    return prices[-8:]
                else:
                    logger.debug(f"📊 Datos BTC insuficientes: {len(prices)} puntos")
                    return prices
            else:
                logger.debug(f"❌ Error API CoinGecko: {response.status_code}")
                return []
                
        except Exception as e:
            logger.debug(f"Error obteniendo histórico BTC: {e}")
            return []

    @final 
    def analyze_btc_trend(self):
        """Analizar tendencia de Bitcoin para ajustar stop-loss"""
        try:
            btc_prices = self.get_btc_price_history(hours=12)
            
            if len(btc_prices) < 4:  # Datos insuficientes
                logger.debug("Datos BTC insuficientes, usando configuración neutral")
                return "NEUTRAL"
            
            # Calcular cambio total en las últimas 12 horas
            price_change = (btc_prices[-1] - btc_prices[0]) / btc_prices[0]
            
            # Contar períodos consecutivos subiendo
            consecutive_up = 0
            max_consecutive_up = 0
            for i in range(1, len(btc_prices)):
                if btc_prices[i] > btc_prices[i-1]:
                    consecutive_up += 1
                    max_consecutive_up = max(max_consecutive_up, consecutive_up)
                else:
                    consecutive_up = 0
            
            # Determinar tendencia
            if price_change > 0.05 and max_consecutive_up >= 6:  # +5% y 6+ períodos subiendo
                logger.info(f"📈 BTC TENDENCIA FUERTE ALCISTA: +{price_change*100:.1f}% en 12h, {max_consecutive_up} períodos alcistas")
                return "STRONG_BULLISH"
            elif price_change > 0.02 and max_consecutive_up >= 3:  # +2% y 3+ períodos subiendo
                logger.info(f"📈 BTC TENDENCIA ALCISTA: +{price_change*100:.1f}% en 12h, {max_consecutive_up} períodos alcistas")
                return "BULLISH"
            elif price_change < -0.05:
                logger.info(f"📉 BTC TENDENCIA BAJISTA: {price_change*100:.1f}% en 12h")
                return "BEARISH"
            else:
                logger.info(f"⚖️ BTC NEUTRAL: {price_change*100:.1f}% en 12h")
                return "NEUTRAL"
                
        except Exception as e:
            logger.debug(f"Error analizando tendencia BTC: {e}")
            return "NEUTRAL"

    @final
    def calculate_dynamic_stop_loss(self, token, entry_price):
        """Calcular stop-loss dinámico basado en tendencia de Bitcoin"""
        if not entry_price:
            return self.stop_loss_price  # Fallback al stop-loss fijo
        
        btc_trend = self.analyze_btc_trend()
        
        if btc_trend == "STRONG_BULLISH":
            stop_percentage = 0.15  # 15% - MÁS TOLERANTE (precio puede bajar más antes de activar)
            logger.info(f"🛡️ Stop-loss TOLERANTE para {token.name}: 15% (tendencia fuerte alcista)")
        elif btc_trend == "BULLISH":
            stop_percentage = 0.12  # 12% - MODERADAMENTE TOLERANTE
            logger.info(f"🛡️ Stop-loss MODERADO para {token.name}: 12% (tendencia alcista)")
        elif btc_trend == "NEUTRAL":
            stop_percentage = 0.17  # 17% - Configuración actual
            logger.info(f"🛡️ Stop-loss NORMAL para {token.name}: 17% (mercado neutral)")
        else:  # BEARISH
            stop_percentage = 0.25  # 25% - MÁS ESTRICTO (activar antes para limitar pérdidas)
            logger.info(f"🛡️ Stop-loss ESTRICTO para {token.name}: 25% (tendencia bajista)")
        
        dynamic_stop = entry_price * (1 - stop_percentage)
        logger.info(f"📊 Stop-loss dinámico para {token.name}: ${dynamic_stop:.3f} (entrada: ${entry_price:.3f})")
        
        return dynamic_stop

    @final
    def detect_high_volatility(self):
        """Detectar si estamos en un período de alta volatilidad"""
        try:
            # Obtener precios de Bitcoin de los últimos 30 minutos
            btc_prices = self.get_btc_price_history(hours=0.5)  # 30 minutos
            
            if len(btc_prices) < 3:
                return False
            
            # Calcular cambio porcentual máximo en 30 minutos
            min_price = min(btc_prices)
            max_price = max(btc_prices)
            volatility_change = (max_price - min_price) / min_price
            
            # Detectar alta volatilidad
            is_high_volatility = volatility_change > self.volatility_threshold
            
            if is_high_volatility != self.high_volatility_mode:
                if is_high_volatility:
                    logger.warning(f"⚠️ ALTA VOLATILIDAD DETECTADA: {volatility_change:.1%} cambio en 30min - ACTIVANDO STOP LOSS AGRESIVO")
                else:
                    logger.info(f"✅ Volatilidad normalizada: {volatility_change:.1%} - STOP LOSS NORMAL")
                self.high_volatility_mode = is_high_volatility
            
            return is_high_volatility
            
        except Exception as e:
            logger.error(f"Error detectando volatilidad: {e}")
            return False

    @final
    def validate_price_before_sell(self, token):
        """Validar precio con múltiples muestras antes de ejecutar venta"""
        try:
            prices = []
            
            # Tomar 3 muestras del precio con pequeñas pausas
            for i in range(self.price_validation_samples):
                current_price = self.get_price(token.token_id, SELL)
                if current_price and current_price > 0:
                    prices.append(current_price)
                
                if i < self.price_validation_samples - 1:
                    import time
                    time.sleep(0.5)  # Pausa de 0.5 segundos entre muestras
            
            if len(prices) < 2:
                logger.warning(f"⚠️ No se pudieron obtener suficientes muestras de precio para {token.name}")
                return False
            
            # Calcular precio promedio y verificar consistencia
            avg_price = sum(prices) / len(prices)
            max_deviation = max(abs(p - avg_price) for p in prices) / avg_price
            
            # Si hay mucha variación entre muestras, algo está mal
            if max_deviation > 0.05:  # 5% de desviación máxima
                logger.error(f"❌ PRECIO INESTABLE para {token.name}: desviación {max_deviation:.1%} - NO VENDER")
                return False
            
            # Actualizar precio validado
            token.price = avg_price
            logger.info(f"✅ Precio validado para {token.name}: ${avg_price:.3f} (muestras: {len(prices)})")
            return True
            
        except Exception as e:
            logger.error(f"Error validando precio para {token.name}: {e}")
            return False

    @final
    def calculate_improved_trailing_stop(self, token, current_price, highest_price):
        """Trailing stop mejorado con límites mínimos y ajuste por volatilidad"""
        try:
            # Detectar alta volatilidad
            is_high_volatility = self.detect_high_volatility()
            
            # Calcular trailing stop según volatilidad
            if is_high_volatility:
                # En alta volatilidad: stop más agresivo pero con mínimo más alto
                trailing_percentage = self.aggressive_stop_loss_percentage
                minimum_stop = max(self.minimum_trailing_stop, current_price * 0.03)  # 3% mínimo
                logger.info(f"🔥 TRAILING STOP AGRESIVO para {token.name}: {trailing_percentage:.1%}")
            else:
                # Condiciones normales
                trailing_percentage = self.normal_stop_loss_percentage
                minimum_stop = self.minimum_trailing_stop
                logger.info(f"📈 Trailing stop normal para {token.name}: {trailing_percentage:.1%}")
            
            # Calcular stop loss
            trailing_stop_price = highest_price * (1 - trailing_percentage)
            
            # Aplicar límite mínimo
            final_stop_price = max(trailing_stop_price, current_price - minimum_stop)
            
            logger.info(f"📊 Trailing stop calculado para {token.name}:")
            logger.info(f"   💰 Precio actual: ${current_price:.3f}")
            logger.info(f"   📈 Precio máximo: ${highest_price:.3f}")
            logger.info(f"   📉 Stop calculado: ${trailing_stop_price:.3f}")
            logger.info(f"   🛡️ Stop final: ${final_stop_price:.3f}")
            logger.info(f"   ⚡ Alta volatilidad: {is_high_volatility}")
            
            return final_stop_price
            
        except Exception as e:
            logger.error(f"Error calculando trailing stop mejorado: {e}")
            # Fallback a cálculo simple
            return highest_price * 0.9  # 10% simple

    @final
    def reset_daily_losses_if_needed(self):
        """Resetear pérdidas diarias si cambió el día"""
        current_date = datetime.now().date()
        if current_date != self.last_reset_date:
            if self.daily_losses > 0:
                logger.info(f"🔄 RESET DIARIO - Pérdidas anteriores: ${self.daily_losses:.2f}")
            self.daily_losses = 0.0
            self.last_reset_date = current_date
            # También resetear contador de pérdidas consecutivas al nuevo día
            if self.consecutive_losses > 0:
                logger.info(f"🔄 Reset pérdidas consecutivas: {self.consecutive_losses} → 0")
                self.consecutive_losses = 0
                self.is_paused_for_losses = False

    @final
    def check_daily_loss_limit(self):
        """Verificar si se alcanzó el límite de pérdida diaria"""
        self.reset_daily_losses_if_needed()
        
        if self.daily_losses >= self.daily_loss_limit:
            if not self.is_paused_for_losses:
                logger.error(f"🚨 LÍMITE DIARIO ALCANZADO: ${self.daily_losses:.2f} >= ${self.daily_loss_limit:.2f}")
                logger.error(f"⏸️ BOT PAUSADO HASTA MAÑANA")
                self.is_paused_for_losses = True
            return True
        return False

    @final
    def record_trade_loss(self, loss_amount):
        """Registrar una pérdida y actualizar contadores"""
        self.reset_daily_losses_if_needed()
        
        self.daily_losses += loss_amount
        self.consecutive_losses += 1
        
        logger.warning(f"📉 PÉRDIDA REGISTRADA: ${loss_amount:.2f}")
        logger.warning(f"📊 Pérdidas del día: ${self.daily_losses:.2f}/${self.daily_loss_limit:.2f}")
        logger.warning(f"🔢 Pérdidas consecutivas: {self.consecutive_losses}/{self.max_consecutive_losses}")
        
        # Verificar límite diario
        if self.check_daily_loss_limit():
            return True
        
        # Verificar pérdidas consecutivas
        if self.consecutive_losses >= self.max_consecutive_losses:
            logger.error(f"🚨 DEMASIADAS PÉRDIDAS CONSECUTIVAS: {self.consecutive_losses}")
            logger.error(f"⏸️ BOT PAUSADO POR SEGURIDAD")
            self.is_paused_for_losses = True
            return True
        
        return False

    @final
    def record_trade_profit(self, profit_amount):
        """Registrar una ganancia y resetear contador consecutivo"""
        if self.consecutive_losses > 0:
            logger.info(f"✅ GANANCIA: ${profit_amount:.2f} - Reset pérdidas consecutivas: {self.consecutive_losses} → 0")
            self.consecutive_losses = 0
            # No quitar la pausa automáticamente, esperar al nuevo día
        else:
            logger.info(f"✅ GANANCIA: ${profit_amount:.2f}")

    @final
    def detect_extreme_volatility(self):
        """Detectar volatilidad extrema que requiere pausa inmediata"""
        try:
            # Verificar si ya estamos en pausa por volatilidad
            if self.last_volatility_pause:
                time_since_pause = (datetime.now() - self.last_volatility_pause).total_seconds()
                if time_since_pause < self.volatility_pause_duration:
                    remaining = self.volatility_pause_duration - time_since_pause
                    logger.debug(f"⏸️ Aún en pausa por volatilidad extrema ({remaining/60:.1f} min restantes)")
                    return True
                else:
                    logger.info(f"✅ Fin de pausa por volatilidad extrema")
                    self.last_volatility_pause = None
            
            # Obtener precios recientes para análisis
            btc_prices = self.get_btc_price_history(hours=0.5)  # 30 minutos
            
            if len(btc_prices) < 3:
                return False
            
            # Calcular volatilidad extrema (cambio máximo en 30 min)
            min_price = min(btc_prices)
            max_price = max(btc_prices)
            volatility_change = (max_price - min_price) / min_price
            
            # Detectar volatilidad extrema
            is_extreme = volatility_change > self.extreme_volatility_threshold
            
            if is_extreme and not self.last_volatility_pause:
                logger.error(f"🚨 VOLATILIDAD EXTREMA DETECTADA: {volatility_change:.1%} > {self.extreme_volatility_threshold:.1%}")
                logger.error(f"⏸️ PAUSA AUTOMÁTICA POR {self.volatility_pause_duration/60:.0f} MINUTOS")
                self.last_volatility_pause = datetime.now()
                return True
            
            return bool(self.last_volatility_pause)
            
        except Exception as e:
            logger.error(f"Error detectando volatilidad extrema: {e}")
            return False

    @final
    def verify_price_sanity(self, token):
        """Verificar que el precio está dentro de rangos razonables"""
        try:
            if token.price < self.price_sanity_min:
                logger.error(f"❌ PRECIO FUERA DE RANGO: {token.name} = ${token.price:.4f} < ${self.price_sanity_min}")
                return False
            
            if token.price > self.price_sanity_max:
                logger.error(f"❌ PRECIO FUERA DE RANGO: {token.name} = ${token.price:.4f} > ${self.price_sanity_max}")
                return False
            
            # Verificar cambios extremos vs último precio conocido
            if token.token_id in self.last_price_validation:
                last_price = self.last_price_validation[token.token_id]
                price_change = abs(token.price - last_price) / last_price
                
                if price_change > 0.5:  # 50% cambio súbito es sospechoso
                    logger.error(f"❌ CAMBIO DE PRECIO EXTREMO: {token.name} ${last_price:.3f} → ${token.price:.3f} ({price_change:.1%})")
                    return False
            
            # Actualizar último precio válido
            self.last_price_validation[token.token_id] = token.price
            return True
            
        except Exception as e:
            logger.error(f"Error verificando cordura de precio: {e}")
            return False

    @final
    def should_pause_for_risk_protection(self):
        """Verificar si el bot debe pausar por protecciones de riesgo"""
        # Verificar límite diario
        if self.check_daily_loss_limit():
            return True, "Límite de pérdida diaria alcanzado"
        
        # Verificar pérdidas consecutivas
        if self.is_paused_for_losses:
            return True, f"Demasiadas pérdidas consecutivas ({self.consecutive_losses})"
        
        # Verificar volatilidad extrema
        if self.detect_extreme_volatility():
            return True, "Volatilidad extrema detectada"
        
        return False, None

    @final
    def get_rsi_indicator(self, periods=14):
        """Calcular RSI simplificado basado en tendencia de Bitcoin"""
        try:
            btc_prices = self.get_btc_price_history(hours=24)
            
            if len(btc_prices) < periods:
                logger.debug("Datos insuficientes para RSI, usando valor neutral")
                return 50  # Valor neutral
            
            # Calcular cambios de precio
            price_changes = [btc_prices[i] - btc_prices[i-1] for i in range(1, len(btc_prices))]
            
            # Separar ganancias y pérdidas
            gains = [change if change > 0 else 0 for change in price_changes]
            losses = [-change if change < 0 else 0 for change in price_changes]
            
            # Calcular promedios
            avg_gain = sum(gains[-periods:]) / periods if gains else 0
            avg_loss = sum(losses[-periods:]) / periods if losses else 0
            
            if avg_loss == 0:
                return 100  # Solo ganancias
            
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
            
            logger.debug(f"RSI calculado: {rsi:.1f}")
            return rsi
            
        except Exception as e:
            logger.debug(f"Error calculando RSI: {e}")
            return 50  # Valor neutral por defecto

    @final
    def get_dynamic_buy_range(self, token):
        """Obtener rango de compra inteligente basado en tendencia y RSI"""
        btc_trend = self.analyze_btc_trend()
        rsi = self.get_rsi_indicator()
        
        logger.info(f"📊 Análisis para compra: Tendencia BTC = {btc_trend}, RSI = {rsi:.1f}")
        
        if btc_trend == "STRONG_BULLISH":
            if rsi < 30:  # Sobreventa en tendencia fuerte alcista
                min_price, max_price = 0.35, 0.42
                logger.info(f"🎯 Rango CONSERVADOR (tendencia fuerte + sobreventa): ${min_price:.3f} - ${max_price:.3f}")
                return min_price, max_price
            else:
                logger.info(f"⏸️ Sin compras en tendencia fuerte alcista (RSI alto: {rsi:.1f})")
                return None, None
        
        elif btc_trend == "BULLISH":
            if rsi < 35:
                min_price, max_price = 0.32, 0.40
                logger.info(f"🎯 Rango MODERADO (tendencia alcista + sobreventa): ${min_price:.3f} - ${max_price:.3f}")
            elif rsi < 45:
                min_price, max_price = 0.30, 0.35
                logger.info(f"🎯 Rango ESTRECHO (tendencia alcista): ${min_price:.3f} - ${max_price:.3f}")
            else:
                logger.info(f"⏸️ RSI alto en tendencia alcista ({rsi:.1f}), esperando")
                return None, None
            return min_price, max_price
        
        elif btc_trend == "NEUTRAL":
            if rsi < 40:
                min_price, max_price = 0.28, 0.38
                logger.info(f"🎯 Rango AGRESIVO (mercado neutral + sobreventa): ${min_price:.3f} - ${max_price:.3f}")
            else:
                min_price, max_price = 0.30, 0.35
                logger.info(f"🎯 Rango ESTÁNDAR (mercado neutral): ${min_price:.3f} - ${max_price:.3f}")
            return min_price, max_price
        
        else:  # BEARISH
            if rsi < 25:  # Solo sobreventa extrema en mercado bajista
                min_price, max_price = 0.25, 0.30
                logger.info(f"🎯 Rango EXTREMO (mercado bajista + sobreventa extrema): ${min_price:.3f} - ${max_price:.3f}")
                return min_price, max_price
            else:
                logger.info(f"⏸️ Mercado bajista, esperando sobreventa extrema (RSI actual: {rsi:.1f})")
                return None, None

    @final
    def detect_sharp_spike_vs_prolonged_trend(self, token_name):
        """Detectar si es un pico puntual (bueno para comprar) vs tendencia bajista prolongada (evitar)"""
        try:
            # Obtener datos de BTC de las últimas 4 horas para análisis detallado
            btc_prices = self.get_btc_price_history(hours=4)
            
            if len(btc_prices) < 8:
                logger.debug("Datos insuficientes para análisis de pico vs tendencia")
                return "UNKNOWN", "Datos insuficientes"
            
            # 1. DETECTAR CAÍDA TOTAL en 4 horas
            total_drop = (btc_prices[0] - btc_prices[-1]) / btc_prices[0]
            
            # 2. CONTAR PERÍODOS CONSECUTIVOS BAJANDO
            consecutive_down = 0
            max_consecutive_down = 0
            for i in range(1, len(btc_prices)):
                if btc_prices[i] < btc_prices[i-1]:
                    consecutive_down += 1
                    max_consecutive_down = max(max_consecutive_down, consecutive_down)
                else:
                    consecutive_down = 0
            
            # 3. DETECTAR REBOTE RECIENTE (últimos 2-3 períodos)
            recent_recovery = 0
            for i in range(max(1, len(btc_prices)-3), len(btc_prices)):
                if btc_prices[i] > btc_prices[i-1]:
                    recent_recovery += 1
            
            # 4. CALCULAR VELOCIDAD DE CAÍDA
            drop_velocity = total_drop / len(btc_prices) if len(btc_prices) > 0 else 0
            
            # LÓGICA DE CLASIFICACIÓN
            
            # PICO PUNTUAL: Caída rápida + rebote reciente
            if (total_drop > 0.08 and  # >8% caída total
                drop_velocity > 0.015 and  # Caída rápida (>1.5% por período)
                recent_recovery >= 1 and  # Al menos 1 período de rebote
                max_consecutive_down <= 5):  # No más de 5 períodos consecutivos bajando
                
                logger.info(f"🎯 PICO PUNTUAL DETECTADO para {token_name}: Caída {total_drop*100:.1f}% + rebote {recent_recovery}/3")
                return "SHARP_SPIKE", f"Caída rápida {total_drop*100:.1f}% con rebote reciente"
            
            # TENDENCIA BAJISTA PROLONGADA: Caída gradual y sostenida
            elif (max_consecutive_down >= 6 and  # 6+ períodos consecutivos bajando
                  total_drop > 0.05 and  # >5% caída total
                  recent_recovery == 0):  # Sin rebote reciente
                
                logger.info(f"🚫 TENDENCIA BAJISTA PROLONGADA para {token_name}: {max_consecutive_down} períodos bajando, sin rebote")
                return "PROLONGED_DOWNTREND", f"Tendencia bajista {max_consecutive_down} períodos sin rebote"
            
            # CAÍDA MODERADA: Entre pico y tendencia
            elif total_drop > 0.03:
                logger.info(f"⚠️ CAÍDA MODERADA para {token_name}: {total_drop*100:.1f}% - Esperando confirmación")
                return "MODERATE_DROP", f"Caída moderada {total_drop*100:.1f}% - evaluando"
            
            # MERCADO ESTABLE
            else:
                logger.info(f"📊 MERCADO ESTABLE para {token_name}: Movimiento normal")
                return "STABLE", "Movimiento normal del mercado"
                
        except Exception as e:
            logger.debug(f"Error analizando pico vs tendencia: {e}")
            return "UNKNOWN", f"Error en análisis: {e}"

    @final
    def should_allow_purchase_in_trend(self, token):
        """Decidir si permitir compra basado en análisis de pico vs tendencia bajista"""
        
        # Verificar si hay un bloqueo activo por tendencia bajista
        if token.token_id in self.trend_purchase_lock:
            lock_time = self.trend_purchase_lock[token.token_id]
            time_since_lock = (datetime.now() - lock_time).total_seconds() / 60  # minutos
            
            # Limpiar bloqueo después de 60 minutos O si hay señales de recuperación
            btc_prices = self.get_btc_price_history(hours=1)
            if len(btc_prices) >= 3:
                recent_recovery = sum(1 for i in range(-3, 0) if btc_prices[i] > btc_prices[i-1])
                if time_since_lock > 60 or recent_recovery >= 2:
                    del self.trend_purchase_lock[token.token_id]
                    logger.info(f"🔓 Bloqueo de tendencia bajista LIBERADO para {token.name}")
                else:
                    logger.info(f"🔒 Token {token.name} sigue bloqueado por tendencia bajista ({time_since_lock:.1f}min)")
                    return False, f"Bloqueado por tendencia bajista (hace {time_since_lock:.1f}min)"
        
        spike_type, reason = self.detect_sharp_spike_vs_prolonged_trend(token.name)
        
        # Solo permitir compras en picos puntuales
        if spike_type == "SHARP_SPIKE":
            logger.info(f"✅ COMPRA AUTORIZADA: {token.name} - {reason}")
            return True, reason
        
        # Bloquear compras en tendencias bajistas prolongadas
        elif spike_type == "PROLONGED_DOWNTREND":
            # Marcar token como bloqueado por tendencia bajista
            self.trend_purchase_lock[token.token_id] = datetime.now()
            logger.info(f"🚫 COMPRA BLOQUEADA: {token.name} - {reason}")
            return False, reason
        
        # Para caídas moderadas, solo permitir si no hemos comprado recientemente
        elif spike_type == "MODERATE_DROP":
            last_purchase = self.last_purchase_time.get(token.token_id)
            if last_purchase:
                time_since_last = (datetime.now() - last_purchase).total_seconds() / 60  # minutos
                if time_since_last < 30:  # Menos de 30 minutos desde última compra
                    logger.info(f"⏸️ COMPRA PAUSADA: {token.name} - Compra reciente hace {time_since_last:.1f}min")
                    return False, f"Compra reciente hace {time_since_last:.1f} minutos"
            
            logger.info(f"⚠️ COMPRA CAUTELOSA: {token.name} - {reason}")
            return True, reason
        
        # Para mercado estable, permitir compra normal
        elif spike_type == "STABLE":
            logger.info(f"📊 COMPRA NORMAL: {token.name} - {reason}")
            return True, reason
        
        # Si no se puede determinar, ser conservador
        else:
            logger.info(f"❓ COMPRA BLOQUEADA: {token.name} - {reason} (modo conservador)")
            return False, reason

    @final
    def confirm_market_bounce(self, token):
        """Confirmar que hay señales de rebote antes de comprar"""
        try:
            # Obtener últimos precios de Bitcoin para detectar rebote
            btc_prices = self.get_btc_price_history(hours=3)  # Últimas 3 horas
            
            if len(btc_prices) < 3:
                logger.debug("Datos insuficientes para confirmar rebote")
                return True  # Permitir compra por defecto
            
            # Contar períodos alcistas recientes
            recent_bullish = 0
            for i in range(1, min(4, len(btc_prices))):  # Últimas 3 comparaciones
                if btc_prices[-i] > btc_prices[-(i+1)]:
                    recent_bullish += 1
            
            # Confirmar rebote si al menos 2 de los últimos 3 períodos son alcistas
            bounce_confirmed = recent_bullish >= 2
            
            if bounce_confirmed:
                logger.info(f"✅ Rebote confirmado: {recent_bullish}/3 períodos alcistas recientes")
            else:
                logger.info(f"⏸️ Rebote no confirmado: {recent_bullish}/3 períodos alcistas")
            
            return bounce_confirmed
            
        except Exception as e:
            logger.debug(f"Error confirmando rebote: {e}")
            return True  # Permitir compra por defecto

    @final
    def detect_support_resistance_simple(self):
        """Detectar si estamos cerca de soporte o resistencia"""
        try:
            btc_prices = self.get_btc_price_history(hours=24)
            
            if len(btc_prices) < 10:
                return "NEUTRAL"
            
            current_price = btc_prices[-1]
            
            # Encontrar máximos y mínimos de las últimas 24 horas
            max_price = max(btc_prices)
            min_price = min(btc_prices)
            
            # Calcular distancias relativas
            distance_to_max = (max_price - current_price) / max_price
            distance_to_min = (current_price - min_price) / min_price
            
            # Determinar posición
            if distance_to_min <= 0.02:  # Menos del 2% desde mínimo
                logger.debug(f"📊 Cerca de SOPORTE: ${current_price:.0f} vs mínimo ${min_price:.0f}")
                return "NEAR_SUPPORT"
            elif distance_to_max <= 0.02:  # Menos del 2% desde máximo
                logger.debug(f"📊 Cerca de RESISTENCIA: ${current_price:.0f} vs máximo ${max_price:.0f}")
                return "NEAR_RESISTANCE"
            else:
                logger.debug(f"📊 Posición NEUTRAL: ${current_price:.0f} (rango: ${min_price:.0f}-${max_price:.0f})")
                return "NEUTRAL"
                
        except Exception as e:
            logger.debug(f"Error detectando soporte/resistencia: {e}")
            return "NEUTRAL"

    @final
    def calculate_momentum(self):
        """Calcular momentum de precio (cambio promedio últimas 6 horas)"""
        try:
            btc_prices = self.get_btc_price_history(hours=6)
            
            if len(btc_prices) < 3:
                return 0.0
            
            # Calcular cambio promedio por hora
            total_change = btc_prices[-1] - btc_prices[0]
            hours = len(btc_prices) - 1
            
            if hours == 0:
                return 0.0
            
            momentum = total_change / btc_prices[0]  # Cambio relativo
            
            logger.debug(f"📊 Momentum 6h: {momentum*100:.2f}% (${btc_prices[0]:.0f} → ${btc_prices[-1]:.0f})")
            return momentum
            
        except Exception as e:
            logger.debug(f"Error calculando momentum: {e}")
            return 0.0

    @final
    def analyze_market_behavior(self):
        """Analizar si el mercado está en tendencia clara o fluctuando"""
        try:
            # Obtener precios de las últimas 2 horas (más granular)
            btc_prices = self.get_btc_price_history(hours=2)
            
            if len(btc_prices) < 8:  # Necesitamos al menos 8 puntos
                logger.debug("📊 Datos insuficientes para análisis de mercado")
                return "UNKNOWN", 0.5, {"type": "UNKNOWN", "strength": 0.5}, 0
            
            # 1. DETECTAR TENDENCIA DOMINANTE
            trend_direction = self.detect_trend_direction(btc_prices)
            
            # 2. CALCULAR VOLATILIDAD (fluctuaciones)
            volatility_score = self.calculate_volatility_score(btc_prices)
            
            # 3. DETECTAR REVERSIONES (cambios de dirección)
            reversal_count = self.count_price_reversals(btc_prices)
            
            # 4. DETERMINAR TIPO DE MERCADO
            market_type = self.classify_market_type(trend_direction, volatility_score, reversal_count)
            
            logger.info(f"📈 ANÁLISIS DE MERCADO: {market_type}")
            logger.info(f"   📊 Tendencia: {trend_direction['type']} ({trend_direction['strength']:.1%})")
            logger.info(f"   🌊 Volatilidad: {volatility_score:.3f}")
            logger.info(f"   🔄 Reversiones: {reversal_count}/8 períodos")
            
            return market_type, volatility_score, trend_direction, reversal_count
            
        except Exception as e:
            logger.debug(f"Error analizando comportamiento de mercado: {e}")
            return "UNKNOWN", 0.5, {"type": "UNKNOWN", "strength": 0.5}, 0

    @final
    def detect_trend_direction(self, prices):
        """Detectar si hay tendencia clara alcista/bajista"""
        total_change = (prices[-1] - prices[0]) / prices[0]
        
        # Contar períodos consecutivos en la misma dirección
        consecutive_same_direction = 0
        max_consecutive = 0
        current_direction = None
        
        for i in range(1, len(prices)):
            change = prices[i] - prices[i-1]
            direction = "UP" if change > 0 else "DOWN" if change < 0 else "FLAT"
            
            if direction == current_direction:
                consecutive_same_direction += 1
            else:
                max_consecutive = max(max_consecutive, consecutive_same_direction)
                consecutive_same_direction = 1
                current_direction = direction
        
        max_consecutive = max(max_consecutive, consecutive_same_direction)
        
        # Determinar fuerza de la tendencia
        trend_strength = max_consecutive / len(prices)
        
        if abs(total_change) > 0.03 and trend_strength > 0.6:  # >3% cambio + >60% mismo sentido
            trend_type = "STRONG_BULLISH" if total_change > 0 else "STRONG_BEARISH"
        elif abs(total_change) > 0.015 and trend_strength > 0.4:  # >1.5% cambio + >40% mismo sentido
            trend_type = "WEAK_BULLISH" if total_change > 0 else "WEAK_BEARISH"
        else:
            trend_type = "SIDEWAYS"
        
        return {
            "type": trend_type,
            "strength": trend_strength,
            "total_change": total_change
        }

    @final
    def calculate_volatility_score(self, prices):
        """Calcular score de volatilidad (fluctuaciones)"""
        if len(prices) < 3:
            return 0
        
        # Calcular cambios porcentuales
        changes = [(prices[i] - prices[i-1]) / prices[i-1] for i in range(1, len(prices))]
        
        # Volatilidad = desviación estándar de los cambios
        avg_change = sum(changes) / len(changes)
        variance = sum((change - avg_change) ** 2 for change in changes) / len(changes)
        volatility = variance ** 0.5
        
        return volatility

    @final
    def count_price_reversals(self, prices):
        """Contar cuántas veces cambia de dirección el precio"""
        if len(prices) < 3:
            return 0
        
        directions = []
        for i in range(1, len(prices)):
            change = prices[i] - prices[i-1]
            if change > 0:
                directions.append("UP")
            elif change < 0:
                directions.append("DOWN")
            else:
                directions.append("FLAT")
        
        # Contar cambios de dirección
        reversals = 0
        for i in range(1, len(directions)):
            if directions[i] != directions[i-1] and directions[i] != "FLAT" and directions[i-1] != "FLAT":
                reversals += 1
        
        return reversals

    @final
    def classify_market_type(self, trend_direction, volatility_score, reversal_count):
        """Clasificar tipo de mercado basado en análisis"""
        trend_type = trend_direction["type"]
        trend_strength = trend_direction["strength"]
        
        # MERCADO PELIGROSO: Tendencia fuerte y persistente
        if trend_type in ["STRONG_BEARISH", "STRONG_BULLISH"] and trend_strength > 0.7:
            return "TRENDING_DANGEROUS"
        
        # MERCADO MUERTO: Sin volatilidad ni movimiento
        elif volatility_score < 0.005 and reversal_count <= 1:
            return "FLAT_BORING"
        
        # MERCADO IDEAL: Alta volatilidad con reversiones frecuentes
        elif volatility_score > 0.01 and reversal_count >= 4:
            return "VOLATILE_IDEAL"
        
        # MERCADO BUENO: Volatilidad moderada con algunos cambios
        elif volatility_score > 0.007 and reversal_count >= 2:
            return "MODERATE_GOOD"
        
        # MERCADO NEUTRAL
        else:
            return "NEUTRAL"

    @final
    def should_trade_in_current_market(self, token_name=None):
        """Decidir si es seguro hacer trading en las condiciones actuales - SMART LOGIC PARA TENDENCIAS"""
        market_type, volatility, trend_direction, reversal_count = self.analyze_market_behavior()
        
        # LÓGICA ESPECIAL: Durante tendencias bajistas fuertes, permitir comprar "Down"
        if market_type == "TRENDING_DANGEROUS" and token_name:
            trend_type = trend_direction.get("type", "")
            
            # Si hay tendencia bajista fuerte Y el token es "Down", permitir trading
            if "BEARISH" in trend_type and "down" in token_name.lower():
                logger.info(f"🎯 TRADING ESPECIAL AUTORIZADO: Tendencia bajista fuerte + token Down = OPORTUNIDAD")
                return True, 0.8, f"{market_type}_SPECIAL_DOWN"
            
            # Si hay tendencia alcista fuerte Y el token es "Up", permitir trading
            elif "BULLISH" in trend_type and "up" in token_name.lower():
                logger.info(f"🎯 TRADING ESPECIAL AUTORIZADO: Tendencia alcista fuerte + token Up = OPORTUNIDAD")
                return True, 0.8, f"{market_type}_SPECIAL_UP"
        
        # Configuración de trading por tipo de mercado (original)
        trading_config = {
            "VOLATILE_IDEAL": {"trade": True, "confidence": 0.9, "reason": "Alta volatilidad con reversiones"},
            "MODERATE_GOOD": {"trade": True, "confidence": 0.7, "reason": "Volatilidad moderada"},
            "NEUTRAL": {"trade": True, "confidence": 0.5, "reason": "Condiciones neutras"},
            "FLAT_BORING": {"trade": False, "confidence": 0.2, "reason": "Mercado sin movimiento"},
            "TRENDING_DANGEROUS": {"trade": False, "confidence": 0.1, "reason": "Tendencia fuerte persistente"},
            "UNKNOWN": {"trade": True, "confidence": 0.4, "reason": "Datos insuficientes"}
        }
        
        config = trading_config.get(market_type, trading_config["UNKNOWN"])
        
        if config["trade"]:
            logger.info(f"✅ TRADING AUTORIZADO: {config['reason']} (confianza: {config['confidence']:.0%})")
        else:
            logger.info(f"⛔ TRADING PAUSADO: {config['reason']} (confianza: {config['confidence']:.0%})")
        
        return config["trade"], config["confidence"], market_type

    @final
    def update_prices(self):
        """Actualizar precios con manejo robusto de errores"""
        if self.market.closed:
            return
        
        updated_count = 0
        for token in self.market.tokens:
            try:
                new_price = self.get_price(token_id=token.token_id)
                if new_price and new_price > 0:
                    token.price = new_price
                    updated_count += 1
                    if token.price == WINNER_PRICE:
                        token.winner = True
                        self.market.closed = True
                        logger.info(f"Market {self.market} closed")
                else:
                    logger.warning(f"Precio inválido para {token.name}: {new_price}")
            except Exception as e:
                logger.error(f"Error actualizando precio de {token.name}: {e}")
                # Continúa con el siguiente token sin parar el bot
        
        if updated_count == 0:
            logger.warning("⚠️ No se pudo actualizar ningún precio - problemas de conexión")
        else:
            logger.debug(f"✅ Precios actualizados: {updated_count}/{len(self.market.tokens)} tokens")

    @final
    def get_price(self, token_id: TokenId, side: str = SELL) -> TokenPrice:
        """Obtener precio con manejo robusto de errores de conexión y gestión de conectividad"""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                price: TokenPrice = self.token_client.get_price(token_id=token_id, side=side)
                
                # Si obtenemos un precio válido, marcar conexión como exitosa
                if price > 0:
                    self.last_successful_connection = datetime.now()
                    self.connection_failures = 0  # Resetear contador de errores
                
                return price
                
            except Exception as e:
                error_msg = str(e)
                
                # Detectar tipos específicos de errores de conectividad
                if any(keyword in error_msg.lower() for keyword in [
                    'connection', 'timeout', 'network', 'dns', 'resolve',
                    'unreachable', 'refused', 'reset', 'failed to resolve'
                ]):
                    # Es un error de conectividad
                    should_pause = self.handle_connection_error(error_msg, "CONNECTIVITY")
                    
                    if should_pause:
                        logger.error(f"🛑 PAUSANDO por error de conectividad en get_price")
                        # Usar precio anterior si existe
                        for token in self.market.tokens:
                            if token.token_id == token_id and hasattr(token, 'price'):
                                logger.warning(f"⚠️ Usando precio anterior: ${token.price}")
                                return token.price
                        return 0.01  # Precio muy bajo para evitar compras erróneas
                
                if attempt == max_retries - 1:
                    # Último intento, usar precio anterior si existe
                    for token in self.market.tokens:
                        if token.token_id == token_id and hasattr(token, 'price'):
                            logger.warning(f"Error obteniendo precio, usando precio anterior: ${token.price}")
                            return token.price
                    # Si no hay precio anterior, usar precio conservador
                    logger.error(f"Error fatal obteniendo precio: {e}")
                    return 0.01  # Precio muy bajo para evitar compras erróneas
                else:
                    logger.warning(f"Error de conexión intento {attempt + 1}/{max_retries}: {e}")
                    import time
                    time.sleep(2 ** attempt)  # Backoff exponencial

    @final
    def print_prices(self):
        for token in self.market.tokens:
            logger.info(f"{token}")
        for share in self.shares:
            logger.info(f"{share}: {self.shares[share]}")

    @final
    def favourite_token(self) -> Token:
        favourite_token = None
        for token in self.market.tokens:
            if favourite_token is None or token.price > favourite_token.price:
                favourite_token = token
        return favourite_token

    @final
    def sync_shares_with_polymarket(self):
        """Sincronizar el tracking interno de shares con el estado real de Polymarket."""
        try:
            logger.debug("🔄 Sincronizando shares con Polymarket...")
            
            # Intentar obtener balance de cada token
            for token in self.market.tokens:
                try:
                    # NOTA: Métodos del API no disponibles actualmente
                    # real_balance = self.user_profile_client.get_token_balance(token.token_id)
                    # Por ahora usar tracking interno
                    logger.debug(f"📊 Usando tracking interno para {token.name}: {self.shares.get(token.token_id, 0):.2f}")
                except Exception as e:
                    logger.warning(f"⚠️ Error sync balance {token.name}: {e}")
            
            logger.debug("✅ Sincronización completada (modo tracking interno)")
            
        except Exception as e:
            logger.warning(f"⚠️ Error en sincronización: {e}")
            logger.debug("🔄 Continuando con tracking interno")

    @final
    def least_favourite_token(self) -> Token:
        least_favourite_token = None
        for token in self.market.tokens:
            if least_favourite_token is None or token.price < least_favourite_token.price:
                least_favourite_token = token
        return least_favourite_token

    @final
    def buy_token(
            self,
            token: Token,
            amount: float,  # Dollars to buy
            price: TokenPrice | None = None,
            order_type: OrderType = OrderType.FAK  # Fill and Kill (FAK) Order
    ) -> bool:
        if price is None:
            price = token.price
        side = BUY
        size = self.dollars_to_shares(amount, token)
        return self.trade_token(token, side, size, price, order_type)

    @final
    def trade_token(
            self,
            token: Token,
            side: str,  # BUY or SELL
            size: int,  # Shares to buy or sell
            price: TokenPrice | None = None,
            order_type: OrderType = OrderType.FAK  # Fill and Kill (FAK) Order
    ) -> bool:
        if price is None:
            price = token.price
        
        # Redondear precio para cumplir con límites de Polymarket
        # Maker amount: máximo 2 decimales, Taker amount: máximo 5 decimales
        price = round(float(price), 3)  # 3 decimales para seguridad
        
        order_args = OrderArgs(
            price=price,
            size=size,
            side=side,
            token_id=token.token_id
        )
        signed_order = self.order_client.create_order(order_args)

        try:
            resp = self.order_client.post_order(order=signed_order, order_type=order_type)
            logger.debug(f"{side} {size} at {price} at ET {self.et_date_utils.get_et_datetime_now()}, token {token}")
            logger.debug(resp)
            
            # Logging detallado de trading
            if side == SELL:
                # Actualizar shares para todos los tipos de orden de venta
                self.shares[token.token_id] -= size
                # Registrar venta
                total_earned, profit = trading_balance.record_sell(token.token_id, size, price)
                current_balance = trading_balance.get_current_balance()
                order_type_str = "GTC" if order_type == OrderType.GTC else "FAK"
                log_sell(f"{token.name} ({order_type_str})", size, price, total_earned, profit, current_balance)
                
                # 🛠️ NUEVO: Registrar pérdidas/ganancias para protecciones de riesgo
                if profit < 0:
                    # Es una pérdida
                    loss_amount = abs(profit)
                    should_pause = self.record_trade_loss(loss_amount)
                    if should_pause:
                        logger.error(f"🚨 BOT PAUSADO por límites de riesgo tras venta de {token.name}")
                else:
                    # Es una ganancia
                    self.record_trade_profit(profit)
                
                # LOG DE TRADE REALIZADO CON ÉXITO
                self._log_trade_executed("VENTA", token.name, size, price, total_earned)
                
            else:
                self.shares[token.token_id] += size
                # Registrar precio de entrada para stop-loss dinámico
                self.entry_prices[token.token_id] = price
                # NUEVO: Registrar timestamp de compra para análisis anti-tendencias
                self.last_purchase_time[token.token_id] = datetime.now()
                logger.info(f"💾 Precio de entrada registrado para {token.name}: ${price:.3f}")
                # Registrar compra
                total_cost = trading_balance.record_buy(token.token_id, token.name, size, price)
                current_balance = trading_balance.get_current_balance()
                log_buy(token.name, size, price, total_cost, current_balance)
                
                # LOG DE TRADE REALIZADO CON ÉXITO
                self._log_trade_executed("COMPRA", token.name, size, price, total_cost)
        except Exception as e:
            error_msg = f"Tried {order_type} {side} {size} at {price} at ET {self.et_date_utils.get_et_datetime_now()}, token {token}"
            logger.error(error_msg)
            logger.error(f"Error posting order: {e}")
            log_error(f"{side} Order", f"{error_msg} - {str(e)}")
            
            # Manejar errores específicos
            error_str = str(e).lower()
            if "not enough balance" in error_str or "allowance" in error_str:
                # Error de balance - limpiar tracking local y forzar resincronización
                if side == SELL:
                    logger.warning(f"❌ BALANCE ERROR: Token {token.name} no disponible para venta")
                    logger.warning(f"🔄 Forzando resincronización de shares...")
                    # Resetear shares locales para este token
                    self.shares[token.token_id] = 0
                    # Limpiar trailing stop si existe
                    if token.token_id in self.highest_prices:
                        del self.highest_prices[token.token_id]
                        logger.info(f"🧹 Trailing stop limpiado para {token.name} (posición cerrada)")
                    # Intentar resincronización inmediata
                    self.sync_shares_with_polymarket()
                elif side == BUY:
                    logger.warning(f"❌ BALANCE ERROR: Fondos insuficientes para comprar {token.name}")
            else:
                # Otros errores - usar workaround original para compras
                if side == BUY:
                    self.shares[token.token_id] += size
                    # NUEVO: Registrar timestamp de compra para análisis anti-tendencias
                    self.last_purchase_time[token.token_id] = datetime.now()
                    # Registrar compra (con error pero posiblemente exitosa)
                    total_cost = trading_balance.record_buy(token.token_id, token.name, size, price)
                    current_balance = trading_balance.get_current_balance()
                    log_buy(f"{token.name} (ERROR)", size, price, total_cost, current_balance)
                    
                    # LOG DE TRADE POSIBLEMENTE REALIZADO (aunque con error reportado)
                    self._log_trade_executed("COMPRA (ERROR REPORTADO)", token.name, size, price, total_cost)
                elif side == SELL:
                    # Para ventas fallidas, NO actualizar shares hasta confirmar éxito
                    logger.warning(f"Sell order failed for {token.name}, shares not updated")
            return False
        return True

    @final
    def job(self):
        try:
            # 🛠️ NUEVA VERIFICACIÓN: Pausar si hay problemas de conectividad
            if self.should_pause_for_connectivity():
                return  # Salir sin operar
            
            # 🛠️ NUEVA VERIFICACIÓN: Protecciones de riesgo
            should_pause, reason = self.should_pause_for_risk_protection()
            if should_pause:
                logger.error(f"🚨 BOT PAUSADO: {reason}")
                return  # Salir sin operar
            
            # 🛠️ NUEVA VERIFICACIÓN: Cargar estado si es necesario tras reconexión
            if self.reconnection_validation_required:
                logger.info("🔄 Validación post-reconexión requerida...")
                if not self.validate_state_after_reconnection():
                    logger.error("❌ Validación fallida, pausando operaciones")
                    self.is_paused_for_reconnection = True
                    return
            
            # Sincronizar shares con Polymarket al inicio del job
            self.sync_shares_with_polymarket()
            
            # Mostrar estado de horarios una vez por minuto (aprox)
            now = datetime.now()
            
            # 🛠️ NUEVA FUNCIONALIDAD: Guardar estado periódicamente
            if now.minute % 5 == 0 and now.second < 10:  # Cada 5 minutos
                self.save_bot_state()
            if now.second < 10:  # Solo en los primeros 10 segundos de cada minuto
                market_duration = self.get_market_duration_hours()
                
                if market_duration > 2:
                    logger.info(f"� MERCADO DIARIO/LARGO ({market_duration:.1f}h restantes) - BLOQUEADO (solo mercados horarios)")
                    # No procesar mercados diarios - salir del job
                    return
                else:
                    if self.is_trading_hours():
                        logger.info(f"� MERCADO HORARIO ({market_duration:.1f}h restantes) - HORARIO PREMIUM ACTIVO ({now.hour:02d}:{now.minute:02d} CET)")
                    else:
                        logger.info(f"� MERCADO HORARIO ({market_duration:.1f}h restantes) - FUERA DE HORARIO PREMIUM ({now.hour:02d}:{now.minute:02d} CET)")
            
            self.update_prices()
            if self.market.closed:
                log_market_scan(self.market.name if hasattr(self.market, 'name') else str(self.market), 0.0, "Mercado Cerrado")
                return

            # Log del escaneo de precios
            for token in self.market.tokens:
                action = "Esperando" 
                if self.should_buy(token):
                    action = "Oportunidad de Compra"
                elif self.should_sell(token):
                    action = "Oportunidad de Venta"
                log_market_scan(token.name, token.price, action)

            self.autosell()
            self.autobuy()
            
            # Log del balance actual cada vez que se ejecuta el job
            stats = trading_balance.get_stats_summary()
            log_balance(stats['net_profit'], stats['total_invested'], stats['total_earned'], stats['net_profit'])
            
        except ConnectionError as e:
            logger.error(f"🌐 Error de conexión en job(): {e}")
            # 🛠️ NUEVA GESTIÓN: Manejar error de conectividad
            should_pause = self.handle_connection_error(str(e), "CONNECTION_ERROR")
            if not should_pause:
                logger.info("🔄 Bot continúa operando con datos previos...")
        except Exception as e:
            logger.error(f"❌ Error inesperado en job(): {e}")
            logger.info("🔄 Bot continúa operando...")

    @final
    def autosell(self):
        for token in self.market.tokens:
            sell = self.should_sell(token)
            if sell:
                # 🛡️ VALIDACIÓN DE SEGURIDAD: Verificar que el token existe en shares
                if token.token_id not in self.shares:
                    continue
                shares = self.shares[token.token_id]
                # Verificar que realmente tenemos shares para vender
                if shares <= 0:
                    logger.debug(f"⚠️ No hay shares para vender de {token.name} (tracking: {shares})")
                    # Limpiar trailing stop si no hay shares
                    if token.token_id in self.highest_prices:
                        del self.highest_prices[token.token_id]
                        logger.info(f"🧹 Trailing stop limpiado para {token.name} (sin shares)")
                    continue
                
                # Verificar shares mínimas para evitar errores de balance
                if shares < 1:
                    logger.debug(f"⚠️ Shares insuficientes para vender {token.name}: {shares}")
                    continue
                
                # Determinar si es stop-loss dinámico o fijo
                entry_price = self.entry_prices.get(token.token_id)
                is_stop_loss = False
                
                if entry_price:
                    dynamic_stop = self.calculate_dynamic_stop_loss(token, entry_price)
                    is_stop_loss = token.price <= dynamic_stop
                else:
                    is_stop_loss = token.price <= self.stop_loss_price
                
                # Intentar venta con validación adicional
                try:
                    if is_stop_loss:
                        # Stop-loss: usar GTC para esperar compradores
                        logger.info(f"� STOP-LOSS: Colocando orden GTC para vender {shares} shares de {token.name} a ${token.price}")
                        success = self.trade_token(token, SELL, shares, token.price, OrderType.GTC)
                        if not success:
                            logger.warning(f"Stop-loss order failed for {token.name}, will retry next cycle")
                    else:
                        # Venta de ganancia: usar GTC para esperar compradores (más paciencia)
                        logger.info(f"💰 PROFIT: Colocando orden GTC para vender {shares} shares de {token.name} a ${token.price}")
                        self.trade_token(token, SELL, shares, token.price, OrderType.GTC)
                    
                    # Limpiar precio de entrada si vendemos todas las shares
                    if shares == self.shares[token.token_id] and token.token_id in self.entry_prices:
                        del self.entry_prices[token.token_id]
                        logger.info(f"🧹 Precio de entrada limpiado para {token.name} (posición cerrada)")
                    
                    # Limpiar tracking de trailing stop si vendemos todas
                    if shares == self.shares[token.token_id]:
                        if token.token_id in self.highest_prices:
                            del self.highest_prices[token.token_id]
                            logger.info(f"🧹 Trailing stop limpiado para {token.name} (posición cerrada)")
                            
                except Exception as e:
                    logger.error(f"Error inesperado en autosell para {token.name}: {e}")
                    # En caso de error, forzar limpieza del estado
                    self.shares[token.token_id] = 0
                    if token.token_id in self.highest_prices:
                        del self.highest_prices[token.token_id]
                    if token.token_id in self.entry_prices:
                        del self.entry_prices[token.token_id]
                    if token.token_id in self.trailing_active:
                        del self.trailing_active[token.token_id]
                    logger.info(f"🧹 Trailing stop limpiado para {token.name} (posición cerrada)")

    def should_sell(self, token: Token) -> bool:
        """
        STOP-LOSS MEJORADO CON PROTECCIONES AVANZADAS:
        - Validación de precios antes de vender
        - Stop loss agresivo en alta volatilidad
        - Trailing stop con límites mínimos
        - Rangos escalonados mejorados
        """
        # 🛡️ VALIDACIÓN DE SEGURIDAD: Verificar que tenemos shares del token
        if token.token_id not in self.shares:
            return False
        
        shares = self.shares[token.token_id]
        if shares == 0:
            return False
        if token.winner:
            return True
        if self.market.closed:
            return True
        
        # 🛠️ NUEVA VALIDACIÓN: Verificar precio antes de vender
        if not self.validate_price_before_sell(token):
            logger.warning(f"⚠️ Precio inválido para {token.name} - NO VENDER")
            return False
        
        # 🛠️ NUEVA VALIDACIÓN: Verificar cordura del precio
        if not self.verify_price_sanity(token):
            logger.error(f"❌ Precio fuera de rango razonable para {token.name} - NO VENDER")
            return False
        
        # Obtener precio de entrada
        entry_price = self.entry_prices.get(token.token_id, token.price)
        
        # 🛠️ MEJORA: Detectar alta volatilidad para stop loss agresivo
        is_high_volatility = self.detect_high_volatility()
        
        # RANGO 1: STOP-LOSS FIJO MEJORADO PARA RANGO 30-45¢
        if entry_price <= 0.45:
            if is_high_volatility:
                # En alta volatilidad: stop loss más agresivo
                fixed_stop_loss = entry_price * (1 - self.aggressive_stop_loss_percentage)
                stop_type = "FIJO AGRESIVO (alta volatilidad)"
            else:
                # Condiciones normales
                fixed_stop_loss = entry_price - 0.10  # 10 centavos de margen
                stop_type = "FIJO NORMAL"
            
            if token.price <= fixed_stop_loss:
                logger.warning(f"🔴 STOP-LOSS {stop_type} ACTIVADO para {token.name}")
                logger.warning(f"💸 Entrada: ${entry_price:.3f} | Actual: ${token.price:.3f} | Stop: ${fixed_stop_loss:.3f}")
                logger.warning(f"📉 Pérdida: ${(entry_price - token.price):.3f}¢ | Volatilidad alta: {is_high_volatility}")
                return True
        
        # RANGO 2: TRAILING STOP MEJORADO DESDE 45¢
        if token.price > 0.45 or (token.token_id in self.highest_prices and self.highest_prices[token.token_id] > 0.45):
            
            # Inicializar tracking desde precio de entrada o 45¢ (lo que sea mayor)
            if token.token_id not in self.highest_prices:
                start_trailing = max(entry_price, 0.45, token.price)
                self.highest_prices[token.token_id] = start_trailing
                logger.info(f"🎯 TRAILING STOP MEJORADO INICIADO para {token.name} desde ${start_trailing:.3f}")
                return False  # Primera vez en trailing, no vender
            
            # Actualizar precio máximo alcanzado
            if token.price > self.highest_prices[token.token_id]:
                old_highest = self.highest_prices[token.token_id]
                self.highest_prices[token.token_id] = token.price
                logger.info(f"📈 NUEVO MÁXIMO para {token.name}: ${old_highest:.3f} → ${token.price:.3f}")
            
            # 🛠️ MEJORA: Usar trailing stop mejorado con límites y volatilidad
            highest = self.highest_prices[token.token_id]
            improved_stop_price = self.calculate_improved_trailing_stop(token, token.price, highest)
            
            if token.price <= improved_stop_price:
                volatility_info = "ALTA VOLATILIDAD" if is_high_volatility else "NORMAL"
                logger.warning(f"📉 TRAILING STOP MEJORADO ACTIVADO para {token.name} ({volatility_info})")
                logger.warning(f"💰 Máximo: ${highest:.3f} | Actual: ${token.price:.3f} | Stop: ${improved_stop_price:.3f}")
                logger.warning(f"📉 Bajó ${(highest - token.price):.3f}¢ desde máximo")
                return True
        
        # Debug: mostrar estado actual
        if entry_price <= 0.45:
            if is_high_volatility:
                fixed_stop = entry_price * (1 - self.aggressive_stop_loss_percentage)
                logger.debug(f"� {token.name} (FIJO AGRESIVO): ${token.price:.3f} | Stop: ${fixed_stop:.3f}")
            else:
                fixed_stop = entry_price - 0.10
                logger.debug(f"🔵 {token.name} (FIJO NORMAL): ${token.price:.3f} | Stop: ${fixed_stop:.3f}")
        else:
            if token.token_id in self.highest_prices:
                highest = self.highest_prices[token.token_id]
                improved_stop = self.calculate_improved_trailing_stop(token, token.price, highest)
                volatility_info = "ALTA VOL" if is_high_volatility else "NORMAL"
                logger.debug(f"🟢 {token.name} (TRAILING {volatility_info}): ${token.price:.3f} | Stop: ${improved_stop:.3f}")
        
        return False

    @final
    def autobuy(self):
        now = datetime.now()
        logger.info(f"🚀 AUTOBUY INICIADO [{now.hour:02d}:{now.minute:02d}:{now.second:02d}]")
        
        # VERIFICACIÓN DE SEGURIDAD: Solo operar en mercados horarios y en ventanas premium
        market_duration = self.get_market_duration_hours()
        
        # Verificar duración del mercado ANTES de autobuy
        market_duration = self.get_market_duration_hours()
        logger.info(f"🔍 AUTOBUY VERIFICACIÓN - Duración del mercado: {market_duration:.1f}h")
        
        # BLOQUEAR MERCADOS DIARIOS COMPLETAMENTE
        if market_duration > 2:
            reason = f"MERCADO LARGO ({market_duration:.1f}h) - BLOQUEADO (solo mercados ≤2h permitidos)"
            self._log_no_trading_reason(now, reason)
            logger.info(f"🚫 SEGURIDAD AUTOBUY [{now.hour:02d}:{now.minute:02d}] - {reason} - COMPRAS BLOQUEADAS")
            return  # SALIR INMEDIATAMENTE - NO PERMITIR COMPRAS EN DIARIOS
        
        # VERIFICAR HORARIO PREMIUM para mercados horarios
        if not self.is_trading_hours():
            reason = f"MERCADO HORARIO ({market_duration:.1f}h restantes) - FUERA DE HORARIO PREMIUM"
            self._log_no_trading_reason(now, reason)
            logger.info(f"🛡️ SEGURIDAD AUTOBUY [{now.hour:02d}:{now.minute:02d}] - {reason} - COMPRAS BLOQUEADAS")
            return  # SALIR INMEDIATAMENTE - NO PERMITIR COMPRAS
        
        logger.info(f"✅ AUTOBUY - Pasó verificación de seguridad, analizando tokens...")
        
        # NUEVO: Logging detallado de cada token antes del análisis
        for token in self.market.tokens:
            logger.info(f"🔍 AUTOBUY - Analizando token: {token.name} | Precio: ${token.price:.3f} | Shares actuales: {self.shares.get(token.token_id, 0)}")
            
            try:
                buy = self.should_buy(token)
                logger.info(f"📊 AUTOBUY - Resultado análisis {token.name}: {'✅ COMPRAR' if buy else '❌ NO COMPRAR'}")
                
                if buy:
                    shares = self.shares_to_buy(token)
                    logger.info(f"💰 AUTOBUY - Ejecutando compra: {token.name} | {shares} shares | ${token.price:.3f}")
                    self.trade_token(token, BUY, shares, token.price)
                    
            except Exception as e:
                logger.error(f"❌ ERROR en should_buy para {token.name}: {e}")
                # Registrar error en log de no trading
                now = datetime.now()
                self._log_no_trading_reason(now, f"ERROR EN SHOULD_BUY - {token.name}: {str(e)}")
                continue  # Continúa con el siguiente token

    def should_buy(self, token: Token) -> bool:
        """Determine if the token should be bought - ANÁLISIS TÉCNICO AVANZADO + RANGO + HORARIOS PREMIUM."""
        
        # DEBUGGING INICIAL: Verificar condiciones básicas - USAR HORA CET
        cet = pytz.timezone('Europe/Madrid')
        now_cet = datetime.now(cet)
        now_local = datetime.now()
        
        debug_time_cet = f"{now_cet.hour:02d}:{now_cet.minute:02d}:{now_cet.second:02d}"
        debug_time_local = f"{now_local.hour:02d}:{now_local.minute:02d}:{now_local.second:02d}"
        
        logger.info(f"🔍 SHOULD_BUY ENTRY [Local:{debug_time_local} | CET:{debug_time_cet}] - Token: {token.name} | Precio: ${token.price:.3f}")
        
        # VERIFICACIÓN INICIAL: Log de entrada
        logger.info(f"📋 SHOULD_BUY - Iniciando análisis completo para {token.name}")
        
        # 🛠️ NUEVA VERIFICACIÓN: Cordura del precio
        if not self.verify_price_sanity(token):
            reason = f"PRECIO FUERA DE RANGO - {token.name}: ${token.price:.4f}"
            self._log_no_trading_reason(now_cet, reason)
            logger.error(f"❌ SHOULD_BUY - {reason}")
            return False
        
        if token.winner:
            reason = f"TOKEN CON GANADOR DEFINIDO - {token.name} ya tiene ganador"
            self._log_no_trading_reason(now_cet, reason)
            logger.info(f"❌ SHOULD_BUY - {token.name} ya tiene ganador definido")
            return False
            
        if self.market.closed:
            reason = f"MERCADO CERRADO - No se puede operar"
            self._log_no_trading_reason(now_cet, reason)
            logger.info(f"❌ SHOULD_BUY - Mercado cerrado")
            return False
        
        # VERIFICACIÓN 1: ¿Estamos en horario premium (solo para mercados cortos)?
        is_trading_time = self.is_trading_hours()
        market_duration = self.get_market_duration_hours()
        
        logger.info(f"🔍 DEBUG SHOULD_BUY [CET:{debug_time_cet}] - Token: {token.name} | Duración: {market_duration:.1f}h | is_trading_hours: {is_trading_time}")
        logger.info(f"✅ SHOULD_BUY - {token.name} pasó verificación 1: Horario premium = {is_trading_time}")
        
        if not is_trading_time:
            if market_duration > 2:
                # Mercado largo - bloqueado
                logger.debug(f"� MERCADO LARGO - BLOQUEADO (solo mercados ≤2h)")
            else:
                reason = f"FUERA DE HORARIO PREMIUM - {token.name} (precio: ${token.price:.3f}) - Solo trading en ventanas 09:00-12:00, 15:30-18:00, 22:00-02:00 CET"
                self._log_no_trading_reason(now_cet, reason)
                logger.info(f"⏸️ MERCADO HORARIO - FUERA DE HORARIO PREMIUM - No trading para {token.name} (precio: ${token.price:.3f})")
                return False
        
        # VERIFICACIÓN 2: Verificar que no tenemos ya shares de este token
        # 🛡️ VALIDACIÓN DE SEGURIDAD: Verificar que el token existe en shares
        if token.token_id not in self.shares:
            self.shares[token.token_id] = 0  # Inicializar si no existe
        
        already_bought = self.shares[token.token_id] > 0
        logger.info(f"✅ SHOULD_BUY - {token.name} pasó verificación 2: Shares actuales = {self.shares[token.token_id]}")
        
        if already_bought:
            reason = f"YA SE POSEE TOKEN - {token.name}: Ya tenemos {self.shares[token.token_id]} shares"
            self._log_no_trading_reason(now_cet, reason)
            logger.info(f"❌ SHOULD_BUY - {token.name} rechazado: Ya tenemos shares")
            return False
        
        # VERIFICACIÓN 3: RANGO BÁSICO: Más permisivo para mercados horarios
        logger.info(f"✅ SHOULD_BUY - {token.name} pasó verificación 3: Precio ${token.price:.3f} en análisis de rango")
        
        # Rango más amplio para mercados horarios (más oportunidades)
        min_price = 0.25  # Más permisivo
        max_price = 0.75  # Más permisivo
        
        if not (min_price <= token.price <= max_price):
            reason = f"PRECIO FUERA DE RANGO - {token.name}: ${token.price:.3f} (rango permitido: ${min_price:.2f}-${max_price:.2f})"
            self._log_no_trading_reason(now_cet, reason)
            logger.debug(f"💰 {token.name}: ${token.price:.3f} fuera del rango ${min_price:.2f}-${max_price:.2f}")
            logger.info(f"❌ SHOULD_BUY - {token.name} rechazado: Precio fuera de rango")
            return False
        
        # VERIFICACIÓN 4: ANÁLISIS DE COMPORTAMIENTO DE MERCADO
        logger.info(f"🔍 SHOULD_BUY - {token.name} iniciando verificación 4: Análisis de mercado")
        
        # SIMPLIFICADO PARA MERCADOS HORARIOS: Verificar duración del mercado
        market_duration = self.get_market_duration_hours()
        
        if market_duration <= 2:  # Mercado horario
            # Para mercados horarios, ser más permisivo con el análisis de mercado
            logger.info(f"✅ SHOULD_BUY - {token.name} MERCADO HORARIO: Análisis de mercado SIMPLIFICADO")
            should_trade, market_confidence, market_type = True, 0.7, "HOURLY_SIMPLIFIED"
        else:
            # Para mercados largos, usar análisis completo
            should_trade, market_confidence, market_type = self.should_trade_in_current_market(token.name)
        
        logger.info(f"✅ SHOULD_BUY - {token.name} completó verificación 4: should_trade={should_trade}, tipo={market_type}")
        
        if not should_trade:
            reason = f"ANÁLISIS DE MERCADO NEGATIVO - {token.name}: Trading pausado por condiciones de mercado ({market_type})"
            self._log_no_trading_reason(now_cet, reason)
            logger.info(f"⛔ {token.name}: Trading pausado por condiciones de mercado ({market_type})")
            return False
        
        # VERIFICACIÓN 5: ANÁLISIS ANTI-TENDENCIAS BAJISTAS PROLONGADAS
        logger.info(f"🔍 SHOULD_BUY - {token.name} iniciando verificación 5: Análisis anti-tendencias")
        
        if market_duration <= 2:  # Mercado horario
            # Para mercados horarios, simplificar análisis anti-tendencia
            logger.info(f"✅ SHOULD_BUY - {token.name} MERCADO HORARIO: Análisis anti-tendencia SIMPLIFICADO")
            can_purchase, spike_reason = True, "Mercado horario - análisis simplificado"
        else:
            # Para mercados largos, usar análisis completo
            can_purchase, spike_reason = self.should_allow_purchase_in_trend(token)
        
        logger.info(f"✅ SHOULD_BUY - {token.name} completó verificación 5: can_purchase={can_purchase}")
        
        if not can_purchase:
            reason = f"PICO VS TENDENCIA - {token.name}: {spike_reason}"
            self._log_no_trading_reason(now_cet, reason)
            logger.info(f"🚫 {token.name}: {spike_reason}")
            return False
        
        # ANÁLISIS TÉCNICO AVANZADO (como trader humano)
        logger.info(f"🔍 SHOULD_BUY - {token.name} iniciando ANÁLISIS TÉCNICO AVANZADO")
        
        if market_duration <= 2:  # Mercado horario
            # Para mercados horarios, usar análisis técnico SIMPLIFICADO
            logger.info(f"✅ SHOULD_BUY - {token.name} MERCADO HORARIO: Análisis técnico SIMPLIFICADO")
            
            # Solo verificar si el precio está en rango (ya verificado antes)
            # y si estamos en horario premium (ya verificado)
            reason = f"MERCADO HORARIO AUTORIZADO - {token.name}: Precio ${token.price:.3f} en rango válido durante horario premium"
            self._log_trading_decision(now_cet, "COMPRA AUTORIZADA", reason, {
                'token': token.name,
                'price': token.price,
                'market_type': 'HOURLY_SIMPLIFIED',
                'duration': market_duration
            })
            
            logger.info(f"✅ SHOULD_BUY - {token.name} APROBADO: Mercado horario con precio válido")
            return True
        
        else:  # Mercado largo - usar análisis técnico completo
            logger.info(f"🔍 SHOULD_BUY - {token.name} MERCADO LARGO: Análisis técnico COMPLETO")
        
        try:
            # 1. Análisis de tendencia de Bitcoin
            btc_trend = self.analyze_btc_trend()
            
            # 2. RSI multi-timeframe
            rsi_current = self.get_rsi_indicator(periods=14)
            
            # 3. Detección de soporte/resistencia
            support_resistance = self.detect_support_resistance_simple()
            
            # 4. Análisis de momentum (últimas 6 horas)
            momentum = self.calculate_momentum()
            
            # LÓGICA DE DECISIÓN (como humano viendo gráficos)
            buy_signals = 0
            total_signals = 0
            
            # Señal 1: Tendencia BTC favorable
            total_signals += 1
            if btc_trend in ["BULLISH", "NEUTRAL"]:
                buy_signals += 1
                logger.debug(f"✅ Tendencia BTC favorable: {btc_trend}")
            else:
                logger.debug(f"❌ Tendencia BTC desfavorable: {btc_trend}")
            
            # Señal 2: RSI en sobreventa o neutral
            total_signals += 1
            if rsi_current <= 50:  # No comprar en sobrecompra
                buy_signals += 1
                logger.debug(f"✅ RSI favorable: {rsi_current:.1f}")
            else:
                logger.debug(f"❌ RSI en sobrecompra: {rsi_current:.1f}")
            
            # Señal 3: Cerca de soporte (buen punto de entrada)
            total_signals += 1
            if support_resistance == "NEAR_SUPPORT":
                buy_signals += 1
                logger.debug(f"✅ Cerca de nivel de soporte")
            elif support_resistance == "NEUTRAL":
                buy_signals += 0.5  # Neutral = medio punto
                logger.debug(f"⚪ Posición neutral en soporte/resistencia")
            else:
                logger.debug(f"❌ Cerca de resistencia, evitando compra")
            
            # Señal 4: Momentum positivo o estable
            total_signals += 1
            if momentum >= -0.02:  # No muy negativo
                buy_signals += 1
                logger.debug(f"✅ Momentum aceptable: {momentum:.3f}")
            else:
                logger.debug(f"❌ Momentum muy negativo: {momentum:.3f}")
            
            # DECISIÓN FINAL (ajustada por condiciones de mercado)
            base_threshold = 0.75
            market_adjusted_threshold = base_threshold * (1 - market_confidence * 0.3)  # Reducir umbral si mercado es ideal
            
            confidence = buy_signals / total_signals
            
            # PREPARAR DATOS PARA LOG DETALLADO
            analysis_summary = {
                'token': token.name,
                'price': token.price,
                'btc_trend': btc_trend,
                'rsi': rsi_current,
                'support_resistance': support_resistance,
                'momentum': momentum,
                'buy_signals': buy_signals,
                'total_signals': total_signals,
                'confidence': confidence,
                'threshold': market_adjusted_threshold,
                'market_type': market_type,
                'market_confidence': market_confidence
            }
            
            if confidence >= market_adjusted_threshold:
                reason = f"ANÁLISIS TÉCNICO POSITIVO - {token.name}: Confianza {confidence*100:.0f}% >= Umbral {market_adjusted_threshold*100:.0f}% | BTC: {btc_trend} | RSI: {rsi_current:.1f} | Momentum: {momentum*100:.1f}% | Soporte: {support_resistance}"
                self._log_trading_decision(now_cet, "COMPRA AUTORIZADA", reason, analysis_summary)
                logger.info(f"✅ COMPRA AUTORIZADA para {token.name}: ${token.price:.3f}")
                logger.info(f"📊 Análisis técnico: {buy_signals}/{total_signals} señales ({confidence*100:.0f}% vs {market_adjusted_threshold*100:.0f}% requerido)")
                logger.info(f"🌊 Condiciones de mercado: {market_type} ({market_confidence:.0%} favorables)")
                return True
            else:
                reason = f"ANÁLISIS TÉCNICO INSUFICIENTE - {token.name}: Confianza {confidence*100:.0f}% < Umbral {market_adjusted_threshold*100:.0f}% | Señales: {buy_signals}/{total_signals} | BTC: {btc_trend} | RSI: {rsi_current:.1f} | Momentum: {momentum*100:.1f}% | Soporte: {support_resistance}"
                self._log_trading_decision(now_cet, "COMPRA RECHAZADA", reason, analysis_summary)
                logger.info(f"⏸️ Compra en pausa para {token.name}: ${token.price:.3f}")
                logger.info(f"📊 Confianza insuficiente: {confidence*100:.0f}% < {market_adjusted_threshold*100:.0f}% requerido")
                logger.info(f"🌊 Mercado: {market_type} (confianza: {market_confidence:.0%})")
                return False
                
        except Exception as e:
            reason = f"ERROR EN ANÁLISIS TÉCNICO - {token.name}: {str(e)}"
            self._log_no_trading_reason(now_cet, reason)
            logger.warning(f"Error en análisis técnico: {e}")
            # Fallback al comportamiento anterior
            logger.info(f"✅ COMPRA AUTORIZADA para {token.name}: ${token.price:.3f} (análisis básico por error)")
            return True

    def shares_to_buy(self, token: Token) -> int:
        # SIEMPRE comprar exactamente 5 shares (mínimo para auto-venta)
        return 5

    @final
    @staticmethod
    def dollars_to_shares(dollars: float, token: Token) -> int:
        return int(round(dollars / token.price, 0) + 1)
