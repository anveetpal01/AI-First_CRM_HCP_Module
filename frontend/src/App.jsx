import { useEffect } from 'react'
import { useDispatch } from 'react-redux'
import ChatPanel from './components/ChatPanel'
import InteractionForm from './components/InteractionForm'
import { loadLatest } from './store/interactionSlice'

export default function App() {
  const dispatch = useDispatch()

  useEffect(() => {
    dispatch(loadLatest())
  }, [dispatch])

  return (
    <div className="app">
      <header className="app-header">
        <h1>Log HCP Interaction</h1>
        <span className="app-badge">AI-First CRM</span>
      </header>
      <main className="split">
        <InteractionForm />
        <ChatPanel />
      </main>
    </div>
  )
}
