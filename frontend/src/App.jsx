
import { useState } from 'react'
import {
  loginUser,
  registerUser,
  getCurrentUser,
} from './services/api'
import Dashboard from './components/Dashboard'
import './App.css'

function App() {
  const [mode, setMode] = useState('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [user, setUser] = useState(null)
  const [token, setToken] = useState(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()

    setError('')
    setMessage('')
    setLoading(true)

    try {
      if (mode === 'register') {
        await registerUser(email, password)

        setMode('login')
        setMessage('Registration successful. Please sign in.')
        setPassword('')
      } else {
        const data = await loginUser(email, password)

        const currentUser = await getCurrentUser(
          data.access_token
        )

        setToken(data.access_token)
        setUser(currentUser)
        setPassword('')
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  function handleLogout() {
    setToken(null)
    setUser(null)
    setEmail('')
    setPassword('')
    setError('')
    setMessage('')
    setMode('login')
  }

  function switchMode() {
    setMode(mode === 'login' ? 'register' : 'login')
    setError('')
    setMessage('')
    setPassword('')
  }

  if (user && token) {
    return (
      <Dashboard
        user={user}
        token={token}
        onLogout={handleLogout}
      />
    )
  }

  return (
    <main className="auth-page">
      <section className="auth-card">
        <h1>WebProbe</h1>

        <p className="subtitle">
          Automated Website Testing Platform
        </p>

        <h2>
          {mode === 'login'
            ? 'Welcome back'
            : 'Create an account'}
        </h2>

        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}

        {message && (
          <p className="success" role="status">
            {message}
          </p>
        )}

        <form onSubmit={handleSubmit}>
          <label htmlFor="email">Email address</label>

          <input
            id="email"
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            autoComplete="email"
            required
          />

          <label htmlFor="password">Password</label>

          <input
            id="password"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            minLength={mode === 'register' ? 8 : undefined}
            maxLength={128}
            autoComplete={
              mode === 'login'
                ? 'current-password'
                : 'new-password'
            }
            required
          />

          <button type="submit" disabled={loading}>
            {loading
              ? 'Please wait...'
              : mode === 'login'
                ? 'Sign in'
                : 'Register'}
          </button>
        </form>

        <button
          className="switch-button"
          onClick={switchMode}
          disabled={loading}
        >
          {mode === 'login'
            ? "Don't have an account? Register"
            : 'Already have an account? Sign in'}
        </button>
      </section>
    </main>
  )
}

export default App
