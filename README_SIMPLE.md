# 🤖 Polymarket Trading Bot

Bot automático de trading para mercados de Bitcoin en Polymarket.

## ⚙️ Configuración Rápida

1. **Instalar dependencias:**
```bash
pip install -r requirements.txt
```

2. **Configurar credenciales** (editar archivo `.env`):
```
PolyAddress=tu_direccion_polymarket
PolyKey=tu_clave_privada
```

## 🚀 Arrancar el Bot

```bash
python start_bot.py
```

O directamente:
```bash
python simple_bot.py
```

## 📊 ¿Qué hace?

- ✅ Monitorea mercados de Bitcoin (diarios y horarios)
- 💰 Compra automáticamente cuando precio: $0.30 - $0.50
- 💸 Vende con ganancia cuando precio ≥ $0.55
- 🛡️ Stop-loss automático cuando precio ≤ $0.25
- 📱 Notificaciones vía Telegram
- 📈 Compra exactamente 5 shares por operación

**Beneficio esperado:** +$0.25 por operación  
**Pérdida máxima:** -$1.25 por operación
