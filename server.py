"""
Blackjack LAN Pro — Server v3
Flask-SocketIO real-time multiplayer with synchronized betting timer
"""

import socket
import eventlet
eventlet.monkey_patch()

from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit, join_room, leave_room
from engine import Table, GamePhase

app = Flask(__name__)
app.config['SECRET_KEY'] = 'blackjack-lan-pro-2024'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

table = Table()
ROOM = 'table'
bet_timer_thread = None


def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return '127.0.0.1'


def broadcast_state():
    """Send personalized state to each player, with error protection.
    
    NOTE: We do NOT send a generic broadcast to ROOM because players are
    already in ROOM — the generic state (without best_move) would overwrite
    the personalized one. Spectators (connected but not joined) get generic.
    """
    try:
        player_sids = set(table.players.keys())
        for sid in list(player_sids):
            try:
                state = table.get_state(for_sid=sid)
                socketio.emit('game_state', state, room=sid)
            except Exception as e:
                print(f"Error sending state to {sid}: {e}")
        # Generic state for spectators only (skip_sid not supported,
        # so we just send to ROOM — players will get it but their
        # personalized state already arrived first and JS uses last-write,
        # so we skip the generic entirely to avoid overwriting best_move)
    except Exception as e:
        print(f"Broadcast error: {e}")


def start_bet_timer():
    """Background thread that ticks the betting countdown."""
    def timer_loop():
        while table.phase == GamePhase.BETTING and not table.bet_timer_expired:
            eventlet.sleep(1)
            if table.phase == GamePhase.BETTING:
                broadcast_state()

        if table.phase == GamePhase.BETTING:
            # Timer expired — sit out non-betters, start round
            table.expire_timer()
            if table.active_players:
                table.start_round()
                if table.phase == GamePhase.PLAYING:
                    _check_auto_advance()
                if table.phase == GamePhase.DEALER:
                    _play_dealer_and_finish()
            else:
                table.reset_round()
            broadcast_state()

    socketio.start_background_task(timer_loop)


@app.route('/')
def index():
    return render_template('index.html')


# ─── Socket Events ──────────────────────────────────────────

@socketio.on('connect')
def on_connect():
    join_room(ROOM)
    emit('game_state', table.get_state())


@socketio.on('disconnect')
def on_disconnect():
    sid = request.sid
    player = table.remove_player(sid)
    if player:
        socketio.emit('player_left', {'name': player.name, 'seat': player.seat}, room=ROOM)
        if table.phase == GamePhase.BETTING and table.check_all_bets_in():
            table.start_round()
            if table.phase == GamePhase.PLAYING:
                _check_auto_advance()
            if table.phase == GamePhase.DEALER:
                _play_dealer_and_finish()
        broadcast_state()


@socketio.on('join_game')
def on_join(data):
    sid = request.sid
    name = data.get('name', 'Player')[:12]
    player = table.add_player(sid, name)
    if player:
        emit('joined', {'seat': player.seat, 'chips': player.chips, 'name': player.name})
        socketio.emit('player_joined', {'name': player.name, 'seat': player.seat}, room=ROOM)
        broadcast_state()
    else:
        emit('error', {'msg': 'Table is full (max 5 players)'})


@socketio.on('place_bet')
def on_bet(data):
    sid = request.sid
    amount = int(data.get('amount', 0))
    pp_bet = int(data.get('pp_bet', 0))
    bet_21_3 = int(data.get('bet_21_3', 0))

    was_waiting = table.phase == GamePhase.WAITING

    if table.place_bet(sid, amount, pp_bet, bet_21_3):
        # If this was the first bet, start the countdown timer
        if was_waiting and table.phase == GamePhase.BETTING:
            start_bet_timer()

        # Check if ALL players have now bet → start immediately
        if table.check_all_bets_in():
            table.start_round()
            if table.phase == GamePhase.PLAYING:
                _check_auto_advance()
            if table.phase == GamePhase.DEALER:
                _play_dealer_and_finish()

        broadcast_state()
    else:
        emit('error', {'msg': 'Invalid bet'})


@socketio.on('insurance')
def on_insurance(data):
    sid = request.sid
    accept = data.get('accept', False)
    if table.place_insurance(sid, accept):
        if table.phase == GamePhase.PLAYING:
            _check_auto_advance()
        broadcast_state()


@socketio.on('action')
def on_action(data):
    sid = request.sid
    action = data.get('action', '')
    result = table.player_action(sid, action)
    if 'error' in result:
        emit('error', {'msg': result['error']})
        return

    if table.phase == GamePhase.DEALER:
        _play_dealer_and_finish()
    else:
        _check_auto_advance()
    broadcast_state()


@socketio.on('new_round')
def on_new_round():
    if table.phase == GamePhase.FINISHED:
        table.reset_round()
        broadcast_state()


def _check_auto_advance():
    if table.phase == GamePhase.PLAYING:
        active = table.active_players
        if all(p.all_done for p in active):
            table.phase = GamePhase.DEALER
            _play_dealer_and_finish()


def _play_dealer_and_finish():
    table.play_dealer()
    table.calculate_payouts()
    broadcast_state()


# ─── Main ────────────────────────────────────────────────────

if __name__ == '__main__':
    local_ip = get_local_ip()
    port = 5000
    print()
    print("=" * 50)
    print("  ♠ BLACKJACK LAN PRO ♠")
    print("=" * 50)
    print(f"  Local:   http://localhost:{port}")
    print(f"  Network: http://{local_ip}:{port}")
    print()
    print("  Share the Network URL with other players!")
    print("  Up to 5 players can join.")
    print("=" * 50)
    print()
    socketio.run(app, host='0.0.0.0', port=port, debug=False)
