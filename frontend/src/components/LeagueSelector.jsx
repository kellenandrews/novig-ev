import './LeagueSelector.css'

/**
 * Sidebar list of leagues.
 *
 * @param {object} props
 * @param {string[]} props.leagues - Sportsbook league keys.
 * @param {string} props.selectedLeague - Currently selected key.
 * @param {(league: string) => void} props.onSelectLeague - Selection handler.
 * @returns {JSX.Element}
 */
function LeagueSelector({ leagues, selectedLeague, onSelectLeague }) {
  return (
    <div className="league-selector">
      <h2>Leagues</h2>
      <div className="league-list">
        {leagues.map((league) => (
          <button
            key={league}
            type="button"
            className={`league-button ${selectedLeague === league ? 'active' : ''}`}
            onClick={() => onSelectLeague(league)}
          >
            {league}
          </button>
        ))}
      </div>
    </div>
  )
}

export default LeagueSelector
