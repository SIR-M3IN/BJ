"""
Blackjack LAN Pro — Bot Test v3
Tests: multi-player betting (the bug), strategy advisor, all game phases
"""

from engine import Table, GamePhase, hand_value, best_move, Hand
import random


def test_multiplay_betting():
    """Test that multiple players can ALL bet — the core bug fix."""
    print("\n" + "=" * 60)
    print("TEST 1: Multi-Player Betting (Bug Fix Verification)")
    print("=" * 60)

    table = Table()

    # Add 3 players
    p1 = table.add_player('p1', 'Alice')
    p2 = table.add_player('p2', 'Bob')
    p3 = table.add_player('p3', 'Charlie')
    print(f"  Added 3 players: Alice(seat {p1.seat}), Bob(seat {p2.seat}), Charlie(seat {p3.seat})")

    assert table.phase == GamePhase.WAITING

    # Player 1 bets
    ok = table.place_bet('p1', 25)
    assert ok, "Alice should be able to bet"
    assert table.phase == GamePhase.BETTING, f"Phase should be BETTING, got {table.phase}"
    assert table.bet_timer_start is not None, "Timer should have started"
    print(f"  Alice bet 25 → phase={table.phase.value}, timer started ✅")

    # KEY TEST: check_all_bets_in should be FALSE (Bob and Charlie haven't bet)
    assert not table.check_all_bets_in(), "check_all_bets_in should be FALSE — Bob and Charlie haven't bet!"
    print(f"  check_all_bets_in = False (2 players still waiting) ✅")

    # Player 2 bets
    ok = table.place_bet('p2', 50)
    assert ok, "Bob should be able to bet"
    assert table.phase == GamePhase.BETTING, f"Phase should still be BETTING, got {table.phase}"
    print(f"  Bob bet 50 → phase={table.phase.value} ✅")

    # Still not all in
    assert not table.check_all_bets_in(), "check_all_bets_in should still be FALSE — Charlie hasn't bet!"
    print(f"  check_all_bets_in = False (1 player still waiting) ✅")

    # Player 3 bets → now all are in
    ok = table.place_bet('p3', 10)
    assert ok, "Charlie should be able to bet"
    assert table.check_all_bets_in(), "check_all_bets_in should now be TRUE"
    print(f"  Charlie bet 10 → all bets in ✅")

    # Start round
    table.start_round()
    assert table.phase in (GamePhase.PLAYING, GamePhase.INSURANCE), f"Should be PLAYING or INSURANCE, got {table.phase}"
    print(f"  Round started → phase={table.phase.value} ✅")
    print(f"  Active players: {[p.name for p in table.active_players]}")
    assert len(table.active_players) == 3, "Should have 3 active players"
    print(f"  ✅ PASSED: All 3 players can bet!")


def test_sit_out():
    """Test that sit-out works when timer expires."""
    print("\n" + "=" * 60)
    print("TEST 2: Sit-Out on Timer Expiry")
    print("=" * 60)

    table = Table()
    p1 = table.add_player('p1', 'Alice')
    p2 = table.add_player('p2', 'Bob')

    table.place_bet('p1', 25)
    assert table.phase == GamePhase.BETTING
    assert not table.check_all_bets_in()
    print(f"  Alice bet → waiting for Bob...")

    # Simulate timer expiry
    table.expire_timer()
    assert p2.sitting_out, "Bob should be sitting out"
    assert table.check_all_bets_in(), "All bets should be 'in' (Bob sitting out)"
    print(f"  Timer expired → Bob sitting out ✅")

    table.start_round()
    assert len(table.active_players) == 1, "Only Alice should be active"
    print(f"  Active players: {[p.name for p in table.active_players]} ✅")
    print(f"  ✅ PASSED!")


def test_strategy_advisor():
    """Test that the strategy advisor returns correct advice."""
    print("\n" + "=" * 60)
    print("TEST 3: Strategy Advisor")
    print("=" * 60)

    dealer_ace = {'rank': 'A', 'suit': 'spades'}
    dealer_6 = {'rank': '6', 'suit': 'hearts'}
    dealer_10 = {'rank': '10', 'suit': 'clubs'}

    # Hard 16 vs dealer 10 → HIT
    h = Hand()
    h.cards = [{'rank': '10', 'suit': 'hearts'}, {'rank': '6', 'suit': 'clubs'}]
    move = best_move(h, dealer_10)
    assert move == 'HIT', f"Hard 16 vs 10 should be HIT, got {move}"
    print(f"  Hard 16 vs 10 → {move} ✅")

    # Hard 11 vs 6 → DOUBLE
    h = Hand()
    h.cards = [{'rank': '5', 'suit': 'hearts'}, {'rank': '6', 'suit': 'clubs'}]
    move = best_move(h, dealer_6)
    assert move == 'DOUBLE', f"Hard 11 vs 6 should be DOUBLE, got {move}"
    print(f"  Hard 11 vs 6 → {move} ✅")

    # Pair of 8s vs anything → SPLIT
    h = Hand()
    h.cards = [{'rank': '8', 'suit': 'hearts'}, {'rank': '8', 'suit': 'clubs'}]
    move = best_move(h, dealer_10)
    assert move == 'SPLIT', f"8-8 vs 10 should be SPLIT, got {move}"
    print(f"  8-8 vs 10 → {move} ✅")

    # Soft 17 vs 6 → DOUBLE
    h = Hand()
    h.cards = [{'rank': 'A', 'suit': 'hearts'}, {'rank': '6', 'suit': 'clubs'}]
    move = best_move(h, dealer_6)
    assert move == 'DOUBLE', f"Soft 17 vs 6 should be DOUBLE, got {move}"
    print(f"  Soft 17 vs 6 → {move} ✅")

    # Hard 20 → STAND
    h = Hand()
    h.cards = [{'rank': 'K', 'suit': 'hearts'}, {'rank': 'Q', 'suit': 'clubs'}]
    move = best_move(h, dealer_ace)
    assert move == 'STAND', f"Hard 20 vs A should be STAND, got {move}"
    print(f"  Hard 20 vs A → {move} ✅")

    print(f"  ✅ PASSED!")


def test_empty_dealer_hand():
    """Test that get_state doesn't crash with empty dealer hand."""
    print("\n" + "=" * 60)
    print("TEST 4: Empty Dealer Hand (Crash Fix)")
    print("=" * 60)

    table = Table()
    p1 = table.add_player('p1', 'Alice')

    # During WAITING/BETTING, dealer has no cards
    state = table.get_state(for_sid='p1')
    assert state['dealer'] is not None, "Dealer state should not be None"
    assert state['dealer']['cards'] == [], "Dealer should have empty cards"
    print(f"  get_state with empty dealer hand → OK ✅")

    table.place_bet('p1', 25)
    state = table.get_state(for_sid='p1')
    assert state['dealer'] is not None
    print(f"  get_state during BETTING → OK ✅")

    print(f"  ✅ PASSED!")


def test_full_round_3_players():
    """Full round with 3 players sequentially betting."""
    print("\n" + "=" * 60)
    print("TEST 5: Full Round with 3 Sequential Bettors")
    print("=" * 60)

    table = Table()
    bots = []
    for i, name in enumerate(['Alice', 'Bob', 'Charlie']):
        p = table.add_player(f'bot_{i}', name)
        bots.append(p)

    # Staggered betting
    for i, bot in enumerate(bots):
        bet = (i + 1) * 10
        ok = table.place_bet(bot.sid, bet)
        assert ok, f"{bot.name} should be able to bet {bet}"
        waiting = table.players_waiting_for_bet()
        print(f"  {bot.name} bet {bet} → waiting: {waiting}")

    assert table.check_all_bets_in()
    table.start_round()
    print(f"  Round started, phase={table.phase.value}")

    dealer_up = table.dealer_hand.cards[0]
    for p in table.active_players:
        h = p.hands[0]
        print(f"  {p.name}: {h.cards[0]['rank']},{h.cards[1]['rank']} = {h.value}")

    # Play all hands
    while table.phase == GamePhase.INSURANCE:
        for p in table.active_players:
            table.place_insurance(p.sid, False)

    while table.phase == GamePhase.PLAYING:
        cp = table.current_player
        if not cp: break
        hand = cp.current_hand
        if not hand or hand.is_done: break
        move = best_move(hand, dealer_up)
        action = {'HIT':'hit','STAND':'stand','DOUBLE':'double','SPLIT':'split'}.get(move, 'stand')
        if action == 'split' and (not hand.can_split or hand.bet > cp.chips): action = 'hit'
        if action == 'double' and (not hand.can_double or hand.bet > cp.chips): action = 'hit'
        table.player_action(cp.sid, action)

    assert table.phase == GamePhase.DEALER
    table.play_dealer()
    results = table.calculate_payouts()

    print(f"  Dealer: {table.dealer_hand.value}")
    for r in results:
        for h in r['hands']:
            print(f"  {r['player']}: {h['result']} (payout: {h['payout']})")

    # Verify state has all fields
    state = table.get_state(for_sid='bot_0')
    assert 'best_move' in state
    assert 'bet_timer_remaining' in state
    assert 'waiting_for' in state
    print(f"  ✅ PASSED!")


def test_full_game_15_rounds():
    """Run 15 rounds with 5 bots."""
    print("\n" + "=" * 60)
    print("TEST 6: 15-Round Full Game (5 Bots)")
    print("=" * 60)

    table = Table()
    bots = []
    for i in range(5):
        p = table.add_player(f'bot_{i}', f'Bot_{i+1}')
        bots.append(p)

    for rnd in range(1, 16):
        if table.shoe.needs_shuffle:
            pass  # auto handled

        for bot in bots:
            bet = random.choice([10, 25, 50])
            bet = min(bet, bot.chips)
            if bet > 0:
                table.place_bet(bot.sid, bet)

        if not table.check_all_bets_in():
            table.expire_timer()

        table.start_round()
        dealer_up = table.dealer_hand.cards[0]

        if table.phase == GamePhase.INSURANCE:
            for p in table.active_players:
                table.place_insurance(p.sid, random.random() < 0.2)

        while table.phase == GamePhase.PLAYING:
            cp = table.current_player
            if not cp: break
            hand = cp.current_hand
            if not hand or hand.is_done: break
            move = best_move(hand, dealer_up)
            action = {'HIT':'hit','STAND':'stand','DOUBLE':'double','SPLIT':'split'}.get(move, 'stand')
            if action == 'split' and (not hand.can_split or hand.bet > cp.chips): action = 'hit'
            if action == 'double' and (not hand.can_double or hand.bet > cp.chips): action = 'hit'
            table.player_action(cp.sid, action)

        if table.phase == GamePhase.DEALER:
            table.play_dealer()
        if table.phase == GamePhase.PAYOUT:
            table.calculate_payouts()

        table.reset_round()

    print(f"  15 rounds completed successfully")
    for bot in bots:
        diff = bot.chips - 1000
        print(f"    {bot.name}: {bot.chips} ({'up' if diff >= 0 else 'down'} {abs(diff)})")
    print(f"  ✅ PASSED!")


if __name__ == '__main__':
    print("♠ BLACKJACK LAN PRO v3 — Comprehensive Test Suite")
    print("=" * 60)

    test_multiplay_betting()
    test_sit_out()
    test_strategy_advisor()
    test_empty_dealer_hand()
    test_full_round_3_players()
    test_full_game_15_rounds()

    print("\n" + "=" * 60)
    print("  🏆 ALL TESTS PASSED!")
    print("=" * 60)
