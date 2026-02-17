"""
Blackjack LAN Pro — Game Engine v3
3-deck shoe, Austrian Casino Standard (Dealer hits Soft 17)
Synchronized betting with countdown timer — FIXED
"""

import random
import time
from enum import Enum
from typing import Optional

SUITS = ['hearts', 'diamonds', 'clubs', 'spades']
RANKS = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
SUIT_SYMBOLS = {'hearts': '♥', 'diamonds': '♦', 'clubs': '♣', 'spades': '♠'}
NUM_DECKS = 3
BET_TIMER_SECONDS = 45


def card_value(rank: str) -> int:
    if rank in ('J', 'Q', 'K'):
        return 10
    if rank == 'A':
        return 11
    return int(rank)


def hand_value(cards: list[dict]) -> tuple[int, bool]:
    total = 0
    aces = 0
    for c in cards:
        v = card_value(c['rank'])
        if c['rank'] == 'A':
            aces += 1
        total += v
    while total > 21 and aces > 0:
        total -= 10
        aces -= 1
    soft = aces > 0 and total <= 21
    return total, soft


def card_display(card: dict) -> str:
    return f"{card['rank']}{SUIT_SYMBOLS[card['suit']]}"


class Shoe:
    def __init__(self):
        self.cards: list[dict] = []
        self.played: list[dict] = []
        self.shuffle()

    def shuffle(self):
        self.cards = []
        for _ in range(NUM_DECKS):
            for suit in SUITS:
                for rank in RANKS:
                    self.cards.append({'rank': rank, 'suit': suit})
        random.shuffle(self.cards)
        self.played = []

    def draw(self) -> dict:
        if len(self.cards) == 0:
            self.shuffle()
        card = self.cards.pop()
        self.played.append(card)
        return card

    @property
    def remaining(self) -> int:
        return len(self.cards)

    @property
    def played_count(self) -> int:
        return len(self.played)

    @property
    def needs_shuffle(self) -> bool:
        return len(self.cards) < 15


class Hand:
    def __init__(self, bet: int = 0):
        self.cards: list[dict] = []
        self.bet: int = bet
        self.stood: bool = False
        self.doubled: bool = False
        self.is_split: bool = False
        self.insurance_bet: int = 0
        self.side_bet_pp: int = 0
        self.side_bet_21_3: int = 0
        self.side_bet_pp_result: Optional[dict] = None
        self.side_bet_21_3_result: Optional[dict] = None

    @property
    def value(self) -> int:
        return hand_value(self.cards)[0]

    @property
    def is_soft(self) -> bool:
        return hand_value(self.cards)[1]

    @property
    def is_blackjack(self) -> bool:
        return len(self.cards) == 2 and self.value == 21 and not self.is_split

    @property
    def is_bust(self) -> bool:
        return self.value > 21

    @property
    def can_split(self) -> bool:
        return (len(self.cards) == 2 and
                card_value(self.cards[0]['rank']) == card_value(self.cards[1]['rank']))

    @property
    def can_double(self) -> bool:
        return len(self.cards) == 2

    @property
    def is_done(self) -> bool:
        return self.stood or self.is_bust or self.is_blackjack or self.doubled

    def to_dict(self, hide_second=False) -> dict:
        cards = self.cards.copy()
        if not cards:
            return {
                'cards': [], 'value': 0, 'is_soft': False, 'is_blackjack': False,
                'is_bust': False, 'bet': self.bet, 'stood': False, 'doubled': False,
                'is_split': False, 'can_split': False, 'can_double': False,
                'is_done': False, 'insurance_bet': 0, 'side_bet_pp': self.side_bet_pp,
                'side_bet_21_3': self.side_bet_21_3, 'side_bet_pp_result': None,
                'side_bet_21_3_result': None,
            }
        if hide_second and len(cards) >= 2:
            cards = [cards[0], {'rank': '?', 'suit': 'hidden'}]
        val, soft = hand_value(self.cards) if not hide_second else (card_value(cards[0]['rank']), cards[0]['rank'] == 'A')
        return {
            'cards': cards,
            'value': val if not hide_second else '?',
            'is_soft': soft,
            'is_blackjack': self.is_blackjack if not hide_second else False,
            'is_bust': self.is_bust if not hide_second else False,
            'bet': self.bet,
            'stood': self.stood,
            'doubled': self.doubled,
            'is_split': self.is_split,
            'can_split': self.can_split if not hide_second else False,
            'can_double': self.can_double if not hide_second else False,
            'is_done': self.is_done if not hide_second else False,
            'insurance_bet': self.insurance_bet,
            'side_bet_pp': self.side_bet_pp,
            'side_bet_21_3': self.side_bet_21_3,
            'side_bet_pp_result': self.side_bet_pp_result,
            'side_bet_21_3_result': self.side_bet_21_3_result,
        }


# ─── Side Bet Evaluation ────────────────────────────────────

def evaluate_perfect_pairs(hand: Hand) -> Optional[dict]:
    if len(hand.cards) < 2:
        return None
    c1, c2 = hand.cards[0], hand.cards[1]
    if card_value(c1['rank']) != card_value(c2['rank']):
        return {'type': 'none', 'payout': 0, 'label': 'No Pair'}
    if c1['rank'] == c2['rank'] and c1['suit'] == c2['suit']:
        return {'type': 'perfect', 'payout': 25, 'label': 'Perfect Pair'}
    if c1['suit'] in ('hearts', 'diamonds') and c2['suit'] in ('hearts', 'diamonds'):
        return {'type': 'colored', 'payout': 12, 'label': 'Colored Pair'}
    if c1['suit'] in ('clubs', 'spades') and c2['suit'] in ('clubs', 'spades'):
        return {'type': 'colored', 'payout': 12, 'label': 'Colored Pair'}
    if c1['rank'] == c2['rank']:
        return {'type': 'mixed', 'payout': 6, 'label': 'Mixed Pair'}
    return {'type': 'none', 'payout': 0, 'label': 'No Pair'}


def evaluate_21_plus_3(player_cards: list[dict], dealer_up_card: dict) -> Optional[dict]:
    if len(player_cards) < 2:
        return None
    cards = [player_cards[0], player_cards[1], dealer_up_card]
    suits = [c['suit'] for c in cards]
    rank_names = [c['rank'] for c in cards]

    all_same_suit = len(set(suits)) == 1
    all_same_rank = len(set(rank_names)) == 1

    rank_order = {'A': 1, '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7,
                  '8': 8, '9': 9, '10': 10, 'J': 11, 'Q': 12, 'K': 13}
    ordered = sorted([rank_order.get(c['rank'], 0) for c in cards])
    is_straight = (ordered[2] - ordered[1] == 1 and ordered[1] - ordered[0] == 1)
    if set(rank_names) & {'A', 'K', 'Q'}:
        alt_ordered = sorted([14 if c['rank'] == 'A' else rank_order.get(c['rank'], 0) for c in cards])
        if alt_ordered[2] - alt_ordered[1] == 1 and alt_ordered[1] - alt_ordered[0] == 1:
            is_straight = True

    if all_same_rank and all_same_suit:
        return {'type': 'suited_trips', 'payout': 100, 'label': 'Suited Trips'}
    if is_straight and all_same_suit:
        return {'type': 'straight_flush', 'payout': 40, 'label': 'Straight Flush'}
    if all_same_rank:
        return {'type': 'three_of_a_kind', 'payout': 30, 'label': 'Three of a Kind'}
    if is_straight:
        return {'type': 'straight', 'payout': 10, 'label': 'Straight'}
    if all_same_suit:
        return {'type': 'flush', 'payout': 5, 'label': 'Flush'}
    return {'type': 'none', 'payout': 0, 'label': 'Nothing'}


# ─── Basic Strategy Advisor ─────────────────────────────────

def best_move(hand: Hand, dealer_up_card: dict) -> str:
    """Basic strategy table — exact match to Vegas-Aces chart.
    
    Dealer up card value: 2-10, A(=11).
    Returns: 'HIT', 'STAND', 'DOUBLE', 'SPLIT'
    """
    total = hand.value
    soft = hand.is_soft
    dealer_val = card_value(dealer_up_card['rank'])  # A=11
    can_spl = hand.can_split
    can_dbl = hand.can_double

    # ── IV: Pairs ──
    if can_spl:
        pair_rank = hand.cards[0]['rank']
        pair_val = card_value(pair_rank)

        # A,A and 8,8 → always SPLIT
        if pair_rank == 'A' or pair_val == 8:
            return 'SPLIT'
        # 10,10 → always STAND
        if pair_val == 10:
            return 'STAND'
        # 9,9 → SPLIT except vs 7, 10, A
        if pair_val == 9:
            return 'STAND' if dealer_val in (7, 10, 11) else 'SPLIT'
        # 7,7 → SPLIT vs 2-7
        if pair_val == 7:
            return 'SPLIT' if dealer_val <= 7 else 'HIT'
        # 6,6 → SPLIT vs 2-6
        if pair_val == 6:
            return 'SPLIT' if dealer_val <= 6 else 'HIT'
        # 5,5 → treat as hard 10, never split (DOUBLE vs 2-9, else HIT)
        if pair_val == 5:
            return 'DOUBLE' if can_dbl and dealer_val <= 9 else 'HIT'
        # 4,4 → SPLIT vs 5,6 (chart shows H vs rest)
        if pair_val == 4:
            return 'SPLIT' if dealer_val in (5, 6) else 'HIT'
        # 3,3 → SPLIT vs 2-7
        if pair_val == 3:
            return 'SPLIT' if dealer_val <= 7 else 'HIT'
        # 2,2 → SPLIT vs 2-7
        if pair_val == 2:
            return 'SPLIT' if dealer_val <= 7 else 'HIT'

    # ── III: Soft hands (A,x) ──
    if soft and total <= 21:
        # A,8 / A,9 / A,10 → STAND (soft 19-21)
        if total >= 19:
            return 'STAND'
        # A,7 (soft 18) → S vs 2,7,8; D vs 3-6; H vs 9,10,A
        if total == 18:
            if dealer_val in (2, 7, 8):
                return 'STAND'
            if dealer_val in (3, 4, 5, 6):
                return 'DOUBLE' if can_dbl else 'STAND'
            return 'HIT'
        # A,6 (soft 17) → D vs 3-6, else H
        if total == 17:
            return 'DOUBLE' if can_dbl and dealer_val in (3, 4, 5, 6) else 'HIT'
        # A,5 (soft 16) → D vs 4-6, else H
        if total == 16:
            return 'DOUBLE' if can_dbl and dealer_val in (4, 5, 6) else 'HIT'
        # A,4 (soft 15) → D vs 4-6, else H
        if total == 15:
            return 'DOUBLE' if can_dbl and dealer_val in (4, 5, 6) else 'HIT'
        # A,3 (soft 14) → D vs 5-6, else H
        if total == 14:
            return 'DOUBLE' if can_dbl and dealer_val in (5, 6) else 'HIT'
        # A,2 (soft 13) → D vs 5-6, else H
        if total == 13:
            return 'DOUBLE' if can_dbl and dealer_val in (5, 6) else 'HIT'
        return 'HIT'

    # ── I & II: Hard hands ──
    # 17+ → always STAND
    if total >= 17:
        return 'STAND'
    # 13-16 → STAND vs 2-6, HIT vs 7+
    if total >= 13:
        return 'STAND' if dealer_val <= 6 else 'HIT'
    # 12 → STAND vs 4-6, HIT vs rest
    if total == 12:
        return 'STAND' if dealer_val in (4, 5, 6) else 'HIT'
    # 11 → always DOUBLE (chart: D across the board)
    if total == 11:
        return 'DOUBLE' if can_dbl else 'HIT'
    # 10 → DOUBLE vs 2-9, HIT vs 10,A
    if total == 10:
        return 'DOUBLE' if can_dbl and dealer_val <= 9 else 'HIT'
    # 9 → DOUBLE vs 3-6, HIT vs rest
    if total == 9:
        return 'DOUBLE' if can_dbl and 3 <= dealer_val <= 6 else 'HIT'
    # 5-8 → always HIT
    return 'HIT'


# ─── Game Table ──────────────────────────────────────────────

class GamePhase(Enum):
    WAITING = 'waiting'
    BETTING = 'betting'
    INSURANCE = 'insurance'
    PLAYING = 'playing'
    DEALER = 'dealer'
    PAYOUT = 'payout'
    FINISHED = 'finished'


class Player:
    def __init__(self, sid: str, name: str, seat: int):
        self.sid = sid
        self.name = name
        self.seat = seat
        self.chips = 1000
        self.hands: list[Hand] = []
        self.current_hand_idx = 0
        self.has_bet = False
        self.sitting_out = False
        self.insurance_declined = False

    @property
    def current_hand(self) -> Optional[Hand]:
        if 0 <= self.current_hand_idx < len(self.hands):
            return self.hands[self.current_hand_idx]
        return None

    @property
    def all_done(self) -> bool:
        return all(h.is_done for h in self.hands)

    def to_dict(self, is_self=False) -> dict:
        return {
            'sid': self.sid,
            'name': self.name,
            'seat': self.seat,
            'chips': self.chips,
            'hands': [h.to_dict() for h in self.hands],
            'current_hand_idx': self.current_hand_idx,
            'has_bet': self.has_bet,
            'sitting_out': self.sitting_out,
        }


class Table:
    MAX_PLAYERS = 5

    def __init__(self):
        self.shoe = Shoe()
        self.players: dict[str, Player] = {}
        self.dealer_hand = Hand()
        self.phase = GamePhase.WAITING
        self.current_player_idx = 0
        self.seats: dict[int, Optional[str]] = {i: None for i in range(5)}
        self.round_results: list[dict] = []
        self.bet_timer_start: Optional[float] = None
        self.bet_timer_duration: int = BET_TIMER_SECONDS

    @property
    def active_players(self) -> list[Player]:
        return sorted(
            [p for p in self.players.values() if p.has_bet],
            key=lambda p: p.seat
        )

    @property
    def current_player(self) -> Optional[Player]:
        players = self.active_players
        if 0 <= self.current_player_idx < len(players):
            return players[self.current_player_idx]
        return None

    @property
    def bet_timer_remaining(self) -> float:
        if self.bet_timer_start is None:
            return 0
        elapsed = time.time() - self.bet_timer_start
        remaining = self.bet_timer_duration - elapsed
        return max(0, remaining)

    @property
    def bet_timer_expired(self) -> bool:
        return self.bet_timer_start is not None and self.bet_timer_remaining <= 0

    @property
    def player_count(self) -> int:
        """Number of seated (non-sitting-out) players."""
        return len(self.players)

    def players_waiting_for_bet(self) -> list[str]:
        return [p.name for p in self.players.values()
                if not p.has_bet and not p.sitting_out]

    def add_player(self, sid: str, name: str) -> Optional[Player]:
        if sid in self.players:
            return self.players[sid]
        for seat_num in range(5):
            if self.seats[seat_num] is None:
                player = Player(sid, name, seat_num)
                self.players[sid] = player
                self.seats[seat_num] = sid
                return player
        return None

    def remove_player(self, sid: str) -> Optional[Player]:
        if sid in self.players:
            player = self.players.pop(sid)
            self.seats[player.seat] = None
            return player
        return None

    def place_bet(self, sid: str, amount: int, pp_bet: int = 0, bet_21_3: int = 0) -> bool:
        if self.phase not in (GamePhase.WAITING, GamePhase.BETTING):
            return False
        player = self.players.get(sid)
        if not player or player.has_bet:
            return False
        total_bet = amount + pp_bet + bet_21_3
        if total_bet > player.chips or amount < 1:
            return False
        player.hands = [Hand(bet=amount)]
        player.hands[0].side_bet_pp = pp_bet
        player.hands[0].side_bet_21_3 = bet_21_3
        player.chips -= total_bet
        player.has_bet = True
        player.sitting_out = False
        player.current_hand_idx = 0

        # First bet starts the timer and moves to BETTING phase
        if self.phase == GamePhase.WAITING:
            self.phase = GamePhase.BETTING
            self.bet_timer_start = time.time()

        return True

    def check_all_bets_in(self) -> bool:
        """Check if ALL seated players have bet or are sitting out.
        At least one player must have bet, and NO players should be
        still waiting to bet (not bet and not sitting out)."""
        if len(self.players) == 0:
            return False
        if len(self.active_players) == 0:
            return False
        # Key fix: check that nobody is still waiting
        for p in self.players.values():
            if not p.has_bet and not p.sitting_out:
                return False
        return True

    def expire_timer(self):
        for p in self.players.values():
            if not p.has_bet:
                p.sitting_out = True

    def start_round(self) -> bool:
        active = self.active_players
        if not active:
            return False

        if self.shoe.needs_shuffle:
            self.shoe.shuffle()

        self.dealer_hand = Hand()
        self.round_results = []
        self.bet_timer_start = None

        for _ in range(2):
            for p in active:
                p.hands[0].cards.append(self.shoe.draw())
            self.dealer_hand.cards.append(self.shoe.draw())

        dealer_up = self.dealer_hand.cards[0]
        for p in active:
            h = p.hands[0]
            if h.side_bet_pp > 0:
                h.side_bet_pp_result = evaluate_perfect_pairs(h)
            if h.side_bet_21_3 > 0:
                h.side_bet_21_3_result = evaluate_21_plus_3(h.cards, dealer_up)

        if self.dealer_hand.cards[0]['rank'] == 'A':
            self.phase = GamePhase.INSURANCE
        else:
            self.phase = GamePhase.PLAYING
            self.current_player_idx = 0
            self._skip_done_players()

        return True

    def place_insurance(self, sid: str, accept: bool) -> bool:
        if self.phase != GamePhase.INSURANCE:
            return False
        player = self.players.get(sid)
        if not player or not player.has_bet:
            return False
        if accept:
            ins_amount = player.hands[0].bet // 2
            if ins_amount <= player.chips:
                player.hands[0].insurance_bet = ins_amount
                player.chips -= ins_amount
        player.insurance_declined = True
        all_responded = all(
            p.insurance_declined or p.hands[0].insurance_bet > 0
            for p in self.active_players
        )
        if all_responded:
            self.phase = GamePhase.PLAYING
            self.current_player_idx = 0
            self._skip_done_players()
        return True

    def player_action(self, sid: str, action: str) -> dict:
        if self.phase != GamePhase.PLAYING:
            return {'error': 'Not in playing phase'}
        cp = self.current_player
        if not cp or cp.sid != sid:
            return {'error': 'Not your turn'}
        hand = cp.current_hand
        if not hand or hand.is_done:
            return {'error': 'Hand is done'}

        result = {'action': action, 'player': cp.name}

        if action == 'hit':
            hand.cards.append(self.shoe.draw())
            if hand.is_bust:
                result['bust'] = True
                self._advance_hand(cp)
        elif action == 'stand':
            hand.stood = True
            self._advance_hand(cp)
        elif action == 'double':
            if not hand.can_double:
                return {'error': 'Cannot double'}
            if hand.bet > cp.chips:
                return {'error': 'Not enough chips'}
            cp.chips -= hand.bet
            hand.bet *= 2
            hand.doubled = True
            hand.cards.append(self.shoe.draw())
            self._advance_hand(cp)
        elif action == 'split':
            if not hand.can_split:
                return {'error': 'Cannot split'}
            if hand.bet > cp.chips:
                return {'error': 'Not enough chips'}
            cp.chips -= hand.bet
            new_hand = Hand(bet=hand.bet)
            new_hand.is_split = True
            hand.is_split = True
            new_hand.cards.append(hand.cards.pop())
            hand.cards.append(self.shoe.draw())
            new_hand.cards.append(self.shoe.draw())
            cp.hands.insert(cp.current_hand_idx + 1, new_hand)
            if hand.cards[0]['rank'] == 'A':
                hand.stood = True
                new_hand.stood = True
                self._advance_hand(cp)
        else:
            return {'error': f'Unknown action: {action}'}

        return result

    def _advance_hand(self, player: Player):
        for i in range(player.current_hand_idx + 1, len(player.hands)):
            if not player.hands[i].is_done:
                player.current_hand_idx = i
                return
        player.current_hand_idx = len(player.hands)
        self.current_player_idx += 1
        self._skip_done_players()

    def _skip_done_players(self):
        players = self.active_players
        while self.current_player_idx < len(players):
            p = players[self.current_player_idx]
            p.current_hand_idx = 0
            if p.all_done:
                self.current_player_idx += 1
            else:
                for i, h in enumerate(p.hands):
                    if not h.is_done:
                        p.current_hand_idx = i
                        break
                return
        self.phase = GamePhase.DEALER

    def play_dealer(self) -> list[dict]:
        drawn = []
        any_alive = any(
            not h.is_bust
            for p in self.active_players
            for h in p.hands
        )
        if any_alive:
            while True:
                val, soft = hand_value(self.dealer_hand.cards)
                if val < 17 or (val == 17 and soft):
                    card = self.shoe.draw()
                    self.dealer_hand.cards.append(card)
                    drawn.append(card)
                else:
                    break
        self.dealer_hand.stood = True
        self.phase = GamePhase.PAYOUT
        return drawn

    def calculate_payouts(self) -> list[dict]:
        results = []
        dealer_val = self.dealer_hand.value
        dealer_bj = self.dealer_hand.is_blackjack
        dealer_bust = self.dealer_hand.is_bust

        for player in self.active_players:
            player_results = []
            for hand in player.hands:
                r = {
                    'hand_value': hand.value,
                    'bet': hand.bet,
                    'payout': 0,
                    'result': '',
                    'side_bets': {}
                }

                if hand.insurance_bet > 0:
                    if dealer_bj:
                        ins_win = hand.insurance_bet * 2
                        player.chips += ins_win + hand.insurance_bet
                        r['insurance'] = f'+{ins_win}'
                    else:
                        r['insurance'] = f'-{hand.insurance_bet}'

                if hand.side_bet_pp > 0 and hand.side_bet_pp_result:
                    pp_payout = hand.side_bet_pp * hand.side_bet_pp_result['payout']
                    if pp_payout > 0:
                        player.chips += pp_payout + hand.side_bet_pp
                    r['side_bets']['perfect_pairs'] = {
                        'result': hand.side_bet_pp_result['label'],
                        'payout': pp_payout
                    }

                if hand.side_bet_21_3 > 0 and hand.side_bet_21_3_result:
                    t3_payout = hand.side_bet_21_3 * hand.side_bet_21_3_result['payout']
                    if t3_payout > 0:
                        player.chips += t3_payout + hand.side_bet_21_3
                    r['side_bets']['21_plus_3'] = {
                        'result': hand.side_bet_21_3_result['label'],
                        'payout': t3_payout
                    }

                if hand.is_bust:
                    r['result'] = 'BUST'
                    r['payout'] = 0
                elif hand.is_blackjack and not dealer_bj:
                    payout = int(hand.bet * 2.5)
                    player.chips += payout
                    r['result'] = 'BLACKJACK'
                    r['payout'] = payout
                elif hand.is_blackjack and dealer_bj:
                    player.chips += hand.bet
                    r['result'] = 'PUSH'
                    r['payout'] = hand.bet
                elif dealer_bj:
                    r['result'] = 'LOSE'
                    r['payout'] = 0
                elif dealer_bust:
                    payout = hand.bet * 2
                    player.chips += payout
                    r['result'] = 'WIN'
                    r['payout'] = payout
                elif hand.value > dealer_val:
                    payout = hand.bet * 2
                    player.chips += payout
                    r['result'] = 'WIN'
                    r['payout'] = payout
                elif hand.value == dealer_val:
                    player.chips += hand.bet
                    r['result'] = 'PUSH'
                    r['payout'] = hand.bet
                else:
                    r['result'] = 'LOSE'
                    r['payout'] = 0

                player_results.append(r)

            results.append({
                'player': player.name,
                'sid': player.sid,
                'seat': player.seat,
                'chips': player.chips,
                'hands': player_results
            })

        self.round_results = results
        self.phase = GamePhase.FINISHED
        return results

    def reset_round(self):
        for p in self.players.values():
            p.hands = []
            p.has_bet = False
            p.sitting_out = False
            p.current_hand_idx = 0
            p.insurance_declined = False
        self.dealer_hand = Hand()
        self.current_player_idx = 0
        self.bet_timer_start = None
        self.phase = GamePhase.WAITING

    def get_state(self, for_sid: str = None) -> dict:
        hide_dealer = self.phase in (GamePhase.BETTING, GamePhase.INSURANCE, GamePhase.PLAYING)
        cp = self.current_player

        seats = []
        for seat_num in range(5):
            sid = self.seats[seat_num]
            if sid and sid in self.players:
                p = self.players[sid]
                seats.append(p.to_dict(is_self=(sid == for_sid)))
            else:
                seats.append(None)

        hint = None
        if self.phase == GamePhase.PLAYING and cp and cp.sid == for_sid:
            hand = cp.current_hand
            if hand and not hand.is_done and len(self.dealer_hand.cards) > 0:
                hint = best_move(hand, self.dealer_hand.cards[0])

        return {
            'phase': self.phase.value,
            'dealer': self.dealer_hand.to_dict(hide_second=hide_dealer),
            'seats': seats,
            'current_player': cp.sid if cp else None,
            'current_player_name': cp.name if cp else None,
            'shoe_remaining': self.shoe.remaining,
            'shoe_played': self.shoe.played_count,
            'shoe_total': self.shoe.remaining + self.shoe.played_count,
            'results': self.round_results,
            'best_move': hint,
            'bet_timer_remaining': round(self.bet_timer_remaining, 1),
            'bet_timer_active': self.phase == GamePhase.BETTING and self.bet_timer_start is not None,
            'waiting_for': self.players_waiting_for_bet() if self.phase == GamePhase.BETTING else [],
        }
