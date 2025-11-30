import streamlit as st
import pandas as pd
from datetime import datetime
from models import init_db, get_db, Player, GameSession, Transaction, SessionResult

st.set_page_config(
    page_title="BITL Poker Arena",
    page_icon="🃏",
    layout="wide"
)

init_db()

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@500;700&family=Open+Sans:wght@400;600&display=swap');
    
    :root {
        --bg-deep: #ffffff;
        --bg-light: #f4f4f9;
        --accent-aqua: #007aff;
        --accent-green: #34c759;
        --accent-red: #ff3b30;
        --text-dark: #1c1c1e;
        --text-secondary: #6a6a6a;
    }
    
    .main-title {
        font-family: 'Montserrat', sans-serif;
        font-size: 2.5rem;
        font-weight: 700;
        text-align: center;
        color: var(--text-dark);
        margin-bottom: 0.5rem;
    }
    
    .total-pot-box {
        background: var(--bg-light);
        border-radius: 16px;
        padding: 20px 50px;
        text-align: center;
        box-shadow: 0 4px 10px rgba(0, 0, 0, 0.05);
        margin: 20px auto;
        max-width: 300px;
    }
    
    .pot-label {
        color: var(--text-secondary);
        font-size: 0.9rem;
        text-transform: uppercase;
    }
    
    .pot-amount {
        font-size: 2.5rem;
        font-weight: 700;
        color: var(--accent-aqua);
    }
    
    .player-card {
        background: var(--bg-light);
        border-radius: 16px;
        padding: 20px;
        margin: 10px 0;
        box-shadow: 0 6px 15px rgba(0, 0, 0, 0.08);
    }
    
    .player-name {
        font-family: 'Montserrat', sans-serif;
        font-size: 1.5rem;
        font-weight: 700;
        text-transform: uppercase;
        color: var(--text-dark);
    }
    
    .profit {
        color: #34c759;
        font-weight: 600;
    }
    
    .loss {
        color: #ff3b30;
        font-weight: 600;
    }
    
    .leaderboard-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 16px;
        padding: 20px;
        color: white;
        margin-bottom: 20px;
    }
    
    .stButton > button {
        border-radius: 12px;
        font-weight: 600;
        padding: 10px 20px;
        transition: all 0.2s;
    }
    
    div[data-testid="stMetricValue"] {
        font-size: 1.5rem;
    }
    
    .buy-in-label {
        color: #ff3b30;
        font-weight: 700;
        font-size: 0.9rem;
        margin-bottom: 5px;
    }
    
    .cash-out-label {
        color: #34c759;
        font-weight: 700;
        font-size: 0.9rem;
        margin-bottom: 5px;
    }
    
    .buy-in-section button {
        background-color: #ff3b30 !important;
        color: white !important;
        border: none !important;
    }
    
    .buy-in-section button:hover {
        background-color: #e0342b !important;
    }
    
    .cash-out-section button {
        background-color: #34c759 !important;
        color: white !important;
        border: none !important;
    }
    
    .cash-out-section button:hover {
        background-color: #2db84f !important;
    }
    
    .buyin-btn {
        display: inline-block;
        background-color: #ff3b30;
        color: white;
        border: none;
        padding: 12px 18px;
        border-radius: 8px;
        font-weight: 600;
        margin: 5px 5px 5px 0;
        cursor: pointer;
        font-size: 0.95rem;
        transition: background-color 0.2s;
        width: 100%;
        text-align: center;
    }
    
    .buyin-btn:hover {
        background-color: #e0342b;
    }
    
    .cashout-btn {
        display: inline-block;
        background-color: #34c759;
        color: white;
        border: none;
        padding: 12px 18px;
        border-radius: 8px;
        font-weight: 600;
        margin: 5px 5px 5px 0;
        cursor: pointer;
        font-size: 0.95rem;
        transition: background-color 0.2s;
        width: 100%;
        text-align: center;
    }
    
    .cashout-btn:hover {
        background-color: #2db84f;
    }
</style>
""", unsafe_allow_html=True)

if 'current_session_id' not in st.session_state:
    st.session_state.current_session_id = None
if 'session_players' not in st.session_state:
    st.session_state.session_players = {}

def get_or_create_player(db, name):
    """Get existing player or create new one"""
    name = name.strip().upper()
    player = db.query(Player).filter(Player.name == name).first()
    if not player:
        player = Player(name=name)
        db.add(player)
        db.commit()
        db.refresh(player)
    return player

def get_active_session(db):
    """Get current active session or None"""
    return db.query(GameSession).filter(GameSession.is_active == 1).first()

def create_new_session(db):
    """Create a new game session"""
    session = GameSession(name=f"Session {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    db.add(session)
    db.commit()
    db.refresh(session)
    return session

def add_transaction(db, player_id, session_id, tx_type, amount):
    """Record a transaction and update player stats"""
    tx = Transaction(
        player_id=player_id,
        session_id=session_id,
        transaction_type=tx_type,
        amount=amount
    )
    db.add(tx)
    
    session = db.query(GameSession).filter(GameSession.id == session_id).first()
    if tx_type == "BUY_IN":
        session.total_pot += amount
    else:
        session.total_pot -= amount
    
    db.commit()

def get_session_player_stats(db, session_id):
    """Get current stats for all players in a session"""
    transactions = db.query(Transaction).filter(Transaction.session_id == session_id).all()
    player_stats = {}
    
    for tx in transactions:
        if tx.player_id not in player_stats:
            player = db.query(Player).filter(Player.id == tx.player_id).first()
            player_stats[tx.player_id] = {
                'name': player.name,
                'invested': 0
            }
        
        if tx.transaction_type == "BUY_IN":
            player_stats[tx.player_id]['invested'] += tx.amount
        else:
            player_stats[tx.player_id]['invested'] -= tx.amount
    
    return player_stats

def end_session(db, session_id):
    """End session and update lifetime stats"""
    session = db.query(GameSession).filter(GameSession.id == session_id).first()
    session.is_active = 0
    session.ended_at = datetime.utcnow()
    
    player_stats = get_session_player_stats(db, session_id)
    
    for player_id, stats in player_stats.items():
        player = db.query(Player).filter(Player.id == player_id).first()
        
        profit_loss = -stats['invested']
        
        player.total_profit_loss += profit_loss
        if profit_loss >= 0:
            player.total_cashouts += abs(profit_loss)
        else:
            player.total_buyins += abs(profit_loss)
        player.sessions_played += 1
        
        result = SessionResult(
            player_id=player_id,
            session_id=session_id,
            total_invested=stats['invested'],
            profit_loss=profit_loss
        )
        db.add(result)
    
    db.commit()

def get_lifetime_leaderboard(db):
    """Get all players sorted by total P&L"""
    players = db.query(Player).order_by(Player.total_profit_loss.desc()).all()
    return players

st.markdown('<h1 class="main-title">🃏 BITL Poker Arena</h1>', unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs(["💰 Current Session", "🏆 Lifetime Leaderboard", "📜 Session History", "📊 Transaction Log"])

with tab1:
    db = get_db()
    
    active_session = get_active_session(db)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if active_session:
            st.markdown(f"""
            <div class="total-pot-box">
                <div class="pot-label">TOTAL STAKES ON TABLE</div>
                <div class="pot-amount">₹{active_session.total_pot:,.0f}</div>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown("""
            <div class="total-pot-box">
                <div class="pot-label">NO ACTIVE SESSION</div>
                <div class="pot-amount">₹0</div>
            </div>
            """, unsafe_allow_html=True)
    
    st.divider()
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🎮 Start New Session", use_container_width=True, type="primary"):
            if active_session:
                st.warning("Please end the current session first!")
            else:
                new_session = create_new_session(db)
                st.session_state.session_players = {}
                st.rerun()
    
    with col2:
        if active_session:
            if st.button("🏁 End Session & Settle", use_container_width=True, type="secondary"):
                end_session(db, active_session.id)
                st.session_state.session_players = {}
                st.success("Session ended! Player stats updated.")
                st.rerun()
    
    if active_session:
        st.subheader("Add Player to Session")
        
        existing_players = db.query(Player).all()
        player_names = ["-- Select Existing Player --"] + [p.name for p in existing_players]
        
        col1, col2, col3 = st.columns([2, 1, 2])
        with col1:
            selected_player = st.selectbox("Existing Player", player_names, key="existing_player")
        with col2:
            st.write("OR")
        with col3:
            new_player_name = st.text_input("New Player Name", key="new_player_name")
        
        if st.button("➕ Add Player to Session", use_container_width=True):
            player_name = None
            if new_player_name.strip():
                player_name = new_player_name.strip()
            elif selected_player != "-- Select Existing Player --":
                player_name = selected_player
            
            if player_name:
                player = get_or_create_player(db, player_name)
                if player.id not in st.session_state.session_players:
                    st.session_state.session_players[player.id] = player.name
                    st.success(f"Added {player.name} to session!")
                    st.rerun()
                else:
                    st.warning(f"{player.name} is already in this session!")
            else:
                st.warning("Please select or enter a player name!")
        
        st.divider()
        st.subheader("Players in Session")
        
        player_stats = get_session_player_stats(db, active_session.id)
        
        for pid, pname in list(st.session_state.session_players.items()):
            stats = player_stats.get(pid, {'name': pname, 'invested': 0})
            profit_loss = -stats['invested']
            
            with st.container():
                st.markdown(f"""
                <div class="player-card">
                    <div class="player-name">{pname}</div>
                </div>
                """, unsafe_allow_html=True)
                
                if profit_loss > 0:
                    st.markdown(f"**Net Position:** <span class='profit'>+₹{profit_loss:,.0f} PROFIT</span>", unsafe_allow_html=True)
                elif profit_loss < 0:
                    st.markdown(f"**Net Position:** <span class='loss'>-₹{abs(profit_loss):,.0f} LOSS</span>", unsafe_allow_html=True)
                else:
                    st.write(f"**Net Position:** ₹0 EVEN")
                
                st.markdown("<div style='background-color: rgba(255, 59, 48, 0.15); padding: 15px; border-left: 4px solid #ff3b30; border-radius: 8px; margin: 10px 0;'><p style='color: #ff3b30; font-weight: 700; margin: 0 0 10px 0;'>🔴 BUY-IN (Money In)</p>", unsafe_allow_html=True)
                col1, col2, col3 = st.columns(3)
                with col1:
                    if st.button(f"+ ₹200", key=f"buy200_{pid}"):
                        add_transaction(db, pid, active_session.id, "BUY_IN", 200)
                        st.rerun()
                with col2:
                    if st.button(f"+ ₹500", key=f"buy500_{pid}"):
                        add_transaction(db, pid, active_session.id, "BUY_IN", 500)
                        st.rerun()
                with col3:
                    if st.button(f"+ ₹1000", key=f"buy1000_{pid}"):
                        add_transaction(db, pid, active_session.id, "BUY_IN", 1000)
                        st.rerun()
                st.markdown("</div>", unsafe_allow_html=True)
                
                st.markdown("<div style='background-color: rgba(52, 199, 89, 0.15); padding: 15px; border-left: 4px solid #34c759; border-radius: 8px; margin: 10px 0;'><p style='color: #34c759; font-weight: 700; margin: 0 0 10px 0;'>🟢 CASH-OUT (Money Out)</p>", unsafe_allow_html=True)
                col1, col2, col3 = st.columns(3)
                with col1:
                    if st.button(f"- ₹200", key=f"cash200_{pid}"):
                        add_transaction(db, pid, active_session.id, "CASH_OUT", 200)
                        st.rerun()
                with col2:
                    if st.button(f"- ₹500", key=f"cash500_{pid}"):
                        add_transaction(db, pid, active_session.id, "CASH_OUT", 500)
                        st.rerun()
                with col3:
                    if st.button(f"- ₹1000", key=f"cash1000_{pid}"):
                        add_transaction(db, pid, active_session.id, "CASH_OUT", 1000)
                        st.rerun()
                st.markdown("</div>", unsafe_allow_html=True)
                
                st.markdown("<div style='background-color: #f4f4f9; padding: 12px; border-radius: 8px; margin: 10px 0;'><p style='font-size: 0.85rem; color: #6a6a6a; margin: 0 0 8px 0;'>💰 Custom Amount:</p>", unsafe_allow_html=True)
                col1, col2, col3 = st.columns([2, 1, 1])
                with col1:
                    custom_amount = st.number_input("Custom Amount", min_value=1, value=100, key=f"custom_{pid}", label_visibility="collapsed")
                with col2:
                    if st.button("➕ Buy-In", key=f"add_{pid}"):
                        add_transaction(db, pid, active_session.id, "BUY_IN", custom_amount)
                        st.rerun()
                with col3:
                    if st.button("➖ Cash-Out", key=f"sub_{pid}"):
                        add_transaction(db, pid, active_session.id, "CASH_OUT", custom_amount)
                        st.rerun()
                st.markdown("</div>", unsafe_allow_html=True)
                
                st.divider()
    else:
        st.info("Start a new session to begin tracking!")
    
    db.close()

with tab2:
    st.subheader("🏆 Lifetime Leaderboard")
    st.caption("Cumulative profit/loss across all sessions")
    
    db = get_db()
    players = get_lifetime_leaderboard(db)
    
    if players:
        for i, player in enumerate(players):
            medal = ""
            if i == 0:
                medal = "🥇"
            elif i == 1:
                medal = "🥈"
            elif i == 2:
                medal = "🥉"
            else:
                medal = f"#{i+1}"
            
            col1, col2, col3, col4 = st.columns([1, 3, 2, 2])
            with col1:
                st.markdown(f"### {medal}")
            with col2:
                st.markdown(f"### {player.name}")
            with col3:
                if player.total_profit_loss >= 0:
                    st.markdown(f"<h3 class='profit'>+₹{player.total_profit_loss:,.0f}</h3>", unsafe_allow_html=True)
                else:
                    st.markdown(f"<h3 class='loss'>-₹{abs(player.total_profit_loss):,.0f}</h3>", unsafe_allow_html=True)
            with col4:
                st.write(f"**{player.sessions_played}** sessions")
            
            st.divider()
        
        st.subheader("📊 Leaderboard Stats")
        df = pd.DataFrame([{
            'Player': p.name,
            'Total P&L': p.total_profit_loss,
            'Sessions': p.sessions_played,
            'Created': p.created_at.strftime('%Y-%m-%d') if p.created_at else 'N/A'
        } for p in players])
        
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No players yet! Start a session and add some players.")
    
    db.close()

with tab3:
    st.subheader("📜 Past Sessions")
    
    db = get_db()
    past_sessions = db.query(GameSession).filter(GameSession.is_active == 0).order_by(GameSession.ended_at.desc()).all()
    
    if past_sessions:
        for session in past_sessions:
            with st.expander(f"📅 {session.name or 'Unnamed Session'} - {session.ended_at.strftime('%Y-%m-%d %H:%M') if session.ended_at else 'Unknown'}"):
                results = db.query(SessionResult).filter(SessionResult.session_id == session.id).all()
                
                st.write(f"**Total Pot:** ₹{session.total_pot:,.0f}")
                st.write(f"**Players:** {len(results)}")
                
                for result in results:
                    player = db.query(Player).filter(Player.id == result.player_id).first()
                    if result.profit_loss >= 0:
                        st.markdown(f"- **{player.name}**: <span class='profit'>+₹{result.profit_loss:,.0f}</span>", unsafe_allow_html=True)
                    else:
                        st.markdown(f"- **{player.name}**: <span class='loss'>-₹{abs(result.profit_loss):,.0f}</span>", unsafe_allow_html=True)
    else:
        st.info("No completed sessions yet!")
    
    db.close()

with tab4:
    st.subheader("📊 Transaction Log")
    
    db = get_db()
    
    col1, col2 = st.columns(2)
    with col1:
        sessions = db.query(GameSession).order_by(GameSession.created_at.desc()).all()
        session_options = ["All Sessions"] + [f"{s.name or 'Session'} ({s.created_at.strftime('%m/%d')})" for s in sessions]
        selected_session = st.selectbox("Filter by Session", session_options)
    
    with col2:
        players = db.query(Player).order_by(Player.name).all()
        player_options = ["All Players"] + [p.name for p in players]
        selected_player_filter = st.selectbox("Filter by Player", player_options)
    
    query = db.query(Transaction).order_by(Transaction.created_at.desc())
    
    if selected_session != "All Sessions":
        idx = session_options.index(selected_session) - 1
        if idx >= 0:
            query = query.filter(Transaction.session_id == sessions[idx].id)
    
    if selected_player_filter != "All Players":
        player = db.query(Player).filter(Player.name == selected_player_filter).first()
        if player:
            query = query.filter(Transaction.player_id == player.id)
    
    transactions = query.limit(100).all()
    
    if transactions:
        tx_data = []
        for tx in transactions:
            player = db.query(Player).filter(Player.id == tx.player_id).first()
            tx_data.append({
                'Time': tx.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'Player': player.name if player else 'Unknown',
                'Type': tx.transaction_type,
                'Amount': f"₹{tx.amount:,.0f}"
            })
        
        df = pd.DataFrame(tx_data)
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No transactions recorded yet!")
    
    db.close()

st.sidebar.markdown("### 🃏 BITL Poker Arena")
st.sidebar.markdown("---")
st.sidebar.markdown("""
**Features:**
- 💰 Track buy-ins and cash-outs
- 🏆 Lifetime leaderboard
- 📜 Session history
- 📊 Transaction log

**How it works:**
1. Start a new session
2. Add players
3. Track buy-ins (+) and cash-outs (-)
4. End session to save stats
""")

st.sidebar.markdown("---")
st.sidebar.markdown("### ⚠️ Danger Zone")

if 'confirm_reset' not in st.session_state:
    st.session_state.confirm_reset = False

if st.sidebar.button("🗑️ Reset All Data", type="secondary"):
    st.session_state.confirm_reset = True

if st.session_state.confirm_reset:
    st.sidebar.warning("This will DELETE all players, sessions, and transactions!")
    col1, col2 = st.sidebar.columns(2)
    with col1:
        if st.button("✅ Yes, Reset"):
            db = get_db()
            db.query(Transaction).delete()
            db.query(SessionResult).delete()
            db.query(GameSession).delete()
            db.query(Player).delete()
            db.commit()
            db.close()
            st.session_state.confirm_reset = False
            st.session_state.session_players = {}
            st.success("Database reset complete!")
            st.rerun()
    with col2:
        if st.button("❌ Cancel"):
            st.session_state.confirm_reset = False
            st.rerun()
