import { useEffect, useState } from 'react'
import LeagueSelector from './components/LeagueSelector'
import BetList from './components/BetList'
import { fetchJson } from './api'
import './App.css'

const DEFAULT_LEAGUE = 'basketball_nba'

/**
 * Root component. Loads the league list once, then scans the selected league
 * whenever the selection changes. Requests for a previously selected league
 * are aborted so a slow response cannot overwrite a newer one.
 *
 * @returns {JSX.Element}
 */
function App() {
  const [leagues, setLeagues] = useState([])
  const [selectedLeague, setSelectedLeague] = useState(DEFAULT_LEAGUE)
  const [scan, setScan] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    const controller = new AbortController()
    fetchJson('/api/leagues', controller.signal)
      .then((data) => setLeagues(data.map((league) => league.key)))
      .catch((err) => {
        if (err.name !== 'AbortError') {
          setError(err.message)
        }
      })
    return () => controller.abort()
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    setLoading(true)
    setError(null)
    setScan(null)
    const params = new URLSearchParams({ league: selectedLeague })
    fetchJson(`/api/opportunities?${params}`, controller.signal)
      .then((data) => {
        setScan(data)
        setLoading(false)
      })
      .catch((err) => {
        if (err.name !== 'AbortError') {
          setError(err.message)
          setLoading(false)
        }
      })
    return () => controller.abort()
  }, [selectedLeague])

  return (
    <div className="app">
      <header className="header">
        <div className="logo">
          <h1>NoVIG EV+</h1>
          <p className="tagline">
            {scan ? `Break-even per pick: ${(scan.break_even_prob * 100).toFixed(1)}%` : 'DFS picks priced against no-vig sportsbook odds'}
          </p>
        </div>
      </header>

      <div className="main-content">
        <LeagueSelector
          leagues={leagues}
          selectedLeague={selectedLeague}
          onSelectLeague={setSelectedLeague}
        />
        <BetList
          bets={scan ? scan.opportunities : []}
          league={selectedLeague}
          loading={loading}
          error={error}
          warnings={scan ? scan.errors : {}}
        />
      </div>
    </div>
  )
}

export default App
