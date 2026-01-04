# Bot Simple de Trading Diario + Horario
# Trading de Bitcoin dual: diarios y horarios - compra barato, vende caro

import time
import schedule
from source.config.debug import is_test
from source.interactor.btc.btc_daily_job import BTCDailyJob
from source.interactor.btc.btc_hourly_job import BTCHourlyJob
from source.logger.logger import logger
from source.logger.trading_logger import log_session_start, log_session_end, log_market_scan
from source.logger.trading_balance import trading_balance

def log_both_markets_status(daily_job, hourly_job):
    """Función para mostrar el estado de ambos mercados"""
    # MERCADO DIARIO
    if daily_job.market and daily_job.market.market:
        market = daily_job.market.market
        if market.closed:
            log_market_scan(f"📅 DAILY: {market.question if hasattr(market, 'question') else str(market)}", 0.0, "Mercado Cerrado")
        else:
            for token in market.tokens:
                real_time_price = daily_job.market.get_price(token.token_id)
                action = "Esperando"
                if daily_job.market.should_buy(token):
                    action = "💰 COMPRAR"
                elif daily_job.market.should_sell(token):
                    action = "💸 VENDER"
                log_market_scan(f"📅 DAILY: {token.name}", real_time_price, action)
    else:
        log_market_scan("📅 DAILY: Sin mercado", 0.0, "Buscando mercado...")
    
    # MERCADO HORARIO  
    if hourly_job.market and hourly_job.market.market:
        market = hourly_job.market.market
        if market.closed:
            log_market_scan(f"🕐 HOURLY: {market.question if hasattr(market, 'question') else str(market)}", 0.0, "Mercado Cerrado")
        else:
            for token in market.tokens:
                real_time_price = hourly_job.market.get_price(token.token_id)
                action = "Esperando"
                if hourly_job.market.should_buy(token):
                    action = "💰 COMPRAR"
                elif hourly_job.market.should_sell(token):
                    action = "💸 VENDER"
                log_market_scan(f"🕐 HOURLY: {token.name}", real_time_price, action)
    else:
        log_market_scan("🕐 HOURLY: Sin mercado", 0.0, "Buscando mercado...")

def startup_simple():
    log_session_start()
    logger.info("🚀 Iniciando Bot Simple de Trading Diario + Horario...")
    logger.info("Estrategia CONSERVADORA - Doble cobertura:")
    logger.info("• DAILY: Mercados diarios (1 por día)")
    logger.info("• HOURLY: Mercados horarios (24 por día)")
    logger.info("• Compra cuando precio entre $0.30 - $0.50 (tokens ESTABLES)")
    logger.info("• Vende con GANANCIA cuando precio ≥ $0.55")
    logger.info("• Vende con STOP-LOSS cuando precio ≤ $0.25 (limitar pérdidas)")
    logger.info("• SIEMPRE compra exactamente 5 shares por operación")
    logger.info("Beneficio esperado: +$0.25 | Pérdida máxima: -$1.25")
    
    # Mostrar estadísticas previas
    stats = trading_balance.get_stats_summary()
    logger.info(f"📊 Estadísticas previas: {stats['total_operations']} operaciones, Beneficio neto: ${stats['net_profit']}")
    
    if is_test():
        logger.critical("Running in test mode, skipping script launch.")
        return
    
    # Crear AMBOS jobs: diario y cada hora
    daily_job = BTCDailyJob()
    hourly_job = BTCHourlyJob()
    
    # Configurar mercados iniciales
    daily_job.get_current_market()
    hourly_job.get_current_market()
    
    # Configurar schedules personalizados
    schedule.every(20).seconds.do(lambda: log_both_markets_status(daily_job, hourly_job))
    schedule.every(20).seconds.do(lambda: daily_job.buy() if daily_job.market else None)
    schedule.every(20).seconds.do(lambda: hourly_job.buy() if hourly_job.market else None)
    
    # Actualizar mercados periódicamente
    schedule.every(1).hour.do(lambda: daily_job.get_current_market())
    schedule.every(1).hour.do(lambda: hourly_job.get_current_market())
    
    logger.info("✅ Bot configurado - DAILY + HOURLY cada 20 segundos")
    logger.info("Presiona Ctrl+C para detener")
    
    # Loop principal más simple
    while True:
        try:
            schedule.run_pending()
            time.sleep(10)  # Revisar cada 10 segundos
        except KeyboardInterrupt:
            logger.info("🛑 Bot detenido por el usuario")
            log_session_end()
            break

if __name__ == '__main__':
    startup_simple()
