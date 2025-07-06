# Polymarket-bot
Polymarket bot for making automatic bets.

# Requirements
- Python 3.12
- A [Polymarket account](https://polymarket.com/settings)

# Setup
1. You should add two environment variables
```bash
PolyAddress=0x1234
PolyKey=0x1234
```
Where:
- `PolyAddress` is your public Polymarket account address (go to profile and copy it)
- `PolyKey` is your private key ([Account settings](https://polymarket.com/settings) -> Export private key)
2. Install dependencies:
```bash
pip install -r requirements.txt
```
3. Launch the program
```bash
python -u "main.py"
```
