import { formatPercent } from '../api'
import './BetCard.css'

/**
 * One opportunity: the DFS pick, its fair probability and expected return.
 *
 * @param {object} props
 * @param {object} props.bet - Opportunity from /api/opportunities. Probabilities
 *   and `ev` are fractions (0.583 means 58.3%).
 * @returns {JSX.Element}
 */
function BetCard({ bet }) {
  const side = bet.side === 'over' ? 'over' : 'under'

  return (
    <div className="bet-card">
      <div className="bet-card-header">
        <div className="player-info">
          <h3 className="player-name">{bet.player}</h3>
          <span className="league-badge">{bet.platform}</span>
        </div>
        <div className={`bet-direction ${side}`}>
          {side.toUpperCase()}
        </div>
      </div>

      <div className="bet-card-body">
        <div className="stat-info">
          <span className="stat-label">{bet.stat}</span>
          <span className="stat-line">{bet.dfs_line}</span>
        </div>

        <div className="probability-info">
          <div className="probability-main">
            <span className="probability-label">EV per pick</span>
            <span className="probability-value">{formatPercent(bet.ev, true)}</span>
          </div>
        </div>
      </div>

      <div className="bet-card-footer">
        <div className="odds-detail">
          <span className="odds-label">Fair</span>
          <span className="odds-value">{formatPercent(bet.fair_prob)}</span>
        </div>
        <div className="odds-detail">
          <span className="odds-label">Break-even</span>
          <span className="odds-value">{formatPercent(bet.break_even_prob)}</span>
        </div>
        <div className="line-detail">
          <span className="line-label">Book line</span>
          <span className="line-value">{bet.sportsbook_line}</span>
        </div>
        <div className="line-detail">
          <span className="line-label">Book odds</span>
          <span className="line-value">{bet.sportsbook_odds > 0 ? `+${bet.sportsbook_odds}` : bet.sportsbook_odds}</span>
        </div>
      </div>
    </div>
  )
}

export default BetCard
