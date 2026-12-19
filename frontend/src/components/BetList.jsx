import BetCard from './BetCard'
import { opportunityKey } from '../api'
import './BetList.css'

/**
 * Scrollable list of opportunities for one league, with loading, error and
 * empty states.
 *
 * @param {object} props
 * @param {object[]} props.bets - Opportunities, already sorted by EV.
 * @param {string} props.league - League key shown in the header.
 * @param {boolean} props.loading - True while a scan is in flight.
 * @param {string|null} props.error - Error message from the last scan.
 * @param {Object<string, string>} props.warnings - Per-platform errors.
 * @returns {JSX.Element}
 */
function BetList({ bets, league, loading, error, warnings }) {
  const warningEntries = Object.entries(warnings || {})
  let body

  if (loading) {
    body = <div className="empty-state"><p>Scanning {league}...</p></div>
  } else if (error) {
    body = <div className="empty-state"><p>Scan failed: {error}</p></div>
  } else if (bets.length === 0) {
    body = <div className="empty-state"><p>No +EV picks found for {league}</p></div>
  } else {
    body = (
      <div className="bet-scroll-container">
        {bets.map((bet) => (
          <BetCard key={opportunityKey(bet)} bet={bet} />
        ))}
      </div>
    )
  }

  return (
    <div className="bet-list">
      <div className="bet-list-header">
        <h2>{league}</h2>
        <span className="bet-count">{bets.length} {bets.length === 1 ? 'pick' : 'picks'}</span>
      </div>
      {warningEntries.map(([platform, message]) => (
        <div key={platform} className="empty-state"><p>{platform} unavailable: {message}</p></div>
      ))}
      {body}
    </div>
  )
}

export default BetList
