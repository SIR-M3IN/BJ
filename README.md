# ♠ Blackjack LAN Pro

Local multiplayer Blackjack for up to 5 players in the same network.  
Austrian Casino Standard rules · 3 Decks · Real-time via WebSocket

## Features

- **Casino Rules**: Dealer hits on Soft 17, Split, Double Down (also after Split), Insurance
- **Side Bets**: Perfect Pairs & 21+3
- **Strategy Info**: Built-in basic strategy advisor (ℹ button)
- **Card Counting**: Live shoe tracker (remaining vs. played cards)
- **3-Deck Shoe**: Auto-reshuffle when low
- **Dark Mode UI**: Clean, responsive (mobile + desktop)
- **LAN Multiplayer**: One host, players join via browser

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start the server
python server.py
```

The terminal will show:
```
══════════════════════════════════════════════════
  ♠ BLACKJACK LAN PRO ♠
══════════════════════════════════════════════════
  Local:   http://localhost:5000
  Network: http://192.168.x.x:5000

  Share the Network URL with other players!
══════════════════════════════════════════════════
```

**Players**: Open the Network URL on any device in the same WiFi.

## How to Play

1. Enter your name and join
2. Place your bet (+ optional side bets)
3. All players bet → cards are dealt
4. Take turns: Hit, Stand, Double, Split
5. Use the **ℹ Info** button to see the statistically best move
6. Dealer plays, payouts calculated
7. Click "New Round" to continue

## Rules

| Rule | Setting |
|------|---------|
| Decks | 3 (156 cards) |
| Dealer Soft 17 | Hits |
| Blackjack Payout | 3:2 |
| Double Down | Any 2 cards, also after Split |
| Split | Same value cards |
| Insurance | When dealer shows Ace (2:1) |

### Side Bets

**Perfect Pairs** (on your first 2 cards):
- Perfect Pair (same rank + suit): 25:1
- Colored Pair (same rank + color): 12:1
- Mixed Pair (same rank, different color): 6:1

**21+3** (your first 2 cards + dealer's up card):
- Suited Trips: 100:1
- Straight Flush: 40:1
- Three of a Kind: 30:1
- Straight: 10:1
- Flush: 5:1

## Testing

Run the bot simulation to verify game logic:

```bash
python test_bots.py
```

## Tech Stack

- **Backend**: Python, Flask, Flask-SocketIO, Eventlet
- **Frontend**: HTML5, TailwindCSS (CDN), Socket.IO client
- **No database** — everything runs in memory
