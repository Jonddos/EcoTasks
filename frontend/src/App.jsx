import React, { useEffect, useMemo, useRef, useState } from 'react'
import { api } from './api'

const WS_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8000/ws'

export default function App() {
  const [tasks, setTasks] = useState([])
  const [form, setForm] = useState({ title: '', description: '', due_date: '', tags: '' })
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('all')
  const [tag, setTag] = useState('')
  const [dark, setDark] = useState(false)
  const wsRef = useRef(null)

  const load = async () => {
    const params = {}
    if (q) params.q = q
    if (status !== 'all') params.status = status
    if (tag) params.tag = tag
    const res = await api.get('/tasks', { params })
    setTasks(res.data)
  }

  useEffect(() => { load() }, [q, status, tag])

  useEffect(() => {
    if (dark) document.documentElement.classList.add('dark')
    else document.documentElement.classList.remove('dark')
  }, [dark])

  useEffect(() => {
    // websocket connect
    wsRef.current = new WebSocket(WS_URL)
    wsRef.current.onmessage = () => load()
    wsRef.current.onclose = () => { /* silent */ }
    return () => wsRef.current && wsRef.current.close()
  }, [])

  const create = async () => {
    if (!form.title) return
    const payload = {
      title: form.title,
      description: form.description || undefined,
      due_date: form.due_date || undefined,
      tags: form.tags ? form.tags.split(',').map(t => t.trim()).filter(Boolean) : []
    }
    await api.post('/tasks', payload)
    setForm({ title: '', description: '', due_date: '', tags: '' })
    await load()
  }

  const toggle = async (id, done) => {
    await api.put(`/tasks/${id}`, { done: !done })
    await load()
  }

  const remove = async (id) => {
    if (!confirm('¿Eliminar esta tarea?')) return
    await api.delete(`/tasks/${id}`)
    await load()
  }

  const counts = useMemo(() => {
    const total = tasks.length
    const completed = tasks.filter(t => t.done).length
    const pending = total - completed
    return { total, completed, pending }
  }, [tasks])

  const allTags = useMemo(() => {
    const set = new Set()
    tasks.forEach(t => (t.tags || []).forEach(tag => set.add(tag)))
    return Array.from(set)
  }, [tasks])

  return (
    <div className="container">
      <header className="row" style={{justifyContent:'space-between', alignItems:'center'}}>
        <h1>EcoTasks Plus</h1>
        <button onClick={() => setDark(v => !v)}>{dark ? 'Modo claro' : 'Modo oscuro'}</button>
      </header>

      <section className="card" style={{marginTop:12}}>
        <div className="row">
          <input placeholder="Buscar..." value={q} onChange={e => setQ(e.target.value)} />
          <select value={status} onChange={e => setStatus(e.target.value)}>
            <option value="all">Todas</option>
            <option value="pending">Pendientes</option>
            <option value="done">Completadas</option>
          </select>
          <select value={tag} onChange={e => setTag(e.target.value)}>
            <option value="">Todas las etiquetas</option>
            {allTags.map(t => <option key={t} value={t}>{t}</option>)}
          </select>
          <button className="primary" onClick={load}>Refrescar</button>
        </div>
        <div className="row" style={{marginTop:8}}>
          <span className="pill">Total: {counts.total}</span>
          <span className="pill">Pendientes: {counts.pending}</span>
          <span className="pill">Completadas: {counts.completed}</span>
        </div>
      </section>

      <section className="card" style={{marginTop:12}}>
        <h3>Nueva tarea</h3>
        <div className="row">
          <input placeholder="Título" value={form.title} onChange={e => setForm({...form, title: e.target.value})} style={{flex:1}} />
          <input placeholder="Descripción (opcional)" value={form.description} onChange={e => setForm({...form, description: e.target.value})} style={{flex:1}} />
        </div>
        <div className="row" style={{marginTop:8}}>
          <input type="date" value={form.due_date} onChange={e => setForm({...form, due_date: e.target.value})} />
          <input placeholder="Etiquetas (coma separadas)" value={form.tags} onChange={e => setForm({...form, tags: e.target.value})} style={{flex:1}} />
          <button className="primary" onClick={create}>Agregar</button>
        </div>
        <p className="muted">Ejemplo de etiquetas: reciclaje,plantar,educación</p>
      </section>

      <section style={{marginTop:12, display:'grid', gap:8}}>
        {tasks.map(t => (
          <article key={t.id} className="card" style={{display:'flex', justifyContent:'space-between', alignItems:'center'}}>
            <div style={{maxWidth:'70%'}}>
              <div className={t.done ? 'done' : ''}><strong>{t.title}</strong></div>
              {t.description && <div className="muted">{t.description}</div>}
              <div className="muted">
                {t.due_date ? `Vence: ${t.due_date} • ` : ''}
                Creada: {new Date(t.created_at).toLocaleString()} •
                {' '}Actualizada: {new Date(t.updated_at).toLocaleString()}
              </div>
              <div style={{marginTop:6}}>
                {(t.tags || []).map(tag => <span key={tag} className="pill">{tag}</span>)}
              </div>
            </div>
            <div className="row">
              <button onClick={() => toggle(t.id, t.done)}>{t.done ? 'Desmarcar' : 'Completar'}</button>
              <button onClick={() => remove(t.id)} style={{color:'white', background:'#d33', border:'none'}}>Eliminar</button>
            </div>
          </article>
        ))}
      </section>
    </div>
  )
}