import React, { useEffect, useRef, useState } from 'react'
// @ts-ignore
import * as monaco from 'monaco-editor'

export default function App() {
  const editorRef = useRef<HTMLDivElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [question, setQuestion] = useState<string>('')
  const [rationale, setRationale] = useState<string>('')

  useEffect(() => {
    if (editorRef.current) {
      monaco.editor.create(editorRef.current, {
        value: '// Try coding here...',
        language: 'typescript',
        automaticLayout: true
      })
    }
    const ctx = canvasRef.current!.getContext('2d')!
    ctx.lineWidth = 2
    let drawing = false
    function pos(e: MouseEvent) {
      const rect = canvasRef.current!.getBoundingClientRect()
      return { x: e.clientX - rect.left, y: e.clientY - rect.top }
    }
    canvasRef.current!.addEventListener('mousedown', e => {
      drawing = true
      const p = pos(e); ctx.beginPath(); ctx.moveTo(p.x, p.y)
    })
    canvasRef.current!.addEventListener('mousemove', e => {
      if (!drawing) return
      const p = pos(e); ctx.lineTo(p.x, p.y); ctx.stroke()
    })
    window.addEventListener('mouseup', () => drawing = false)
  }, [])

  async function askAgent() {
    const resp = await fetch('http://localhost:8080/v1/agent/next', {
      method: 'POST',
      headers: { 'Content-Type':'application/json' },
      body: JSON.stringify({
        role: 'SRE', level: 'senior', user_message: 'We need 5x traffic scale plan',
        namespace: 'sre-basics', top_k: 5, orchestrator: 'langgraph'
      })
    })
    const data = await resp.json()
    setQuestion(data.question || '')
    setRationale(data.rationale || '')
  }

  return (
    <div className="p-4" style={{display:'grid', gridTemplateColumns:'1fr 1fr', gap:16, fontFamily:'sans-serif'}}>
      <div>
        <h2>Monaco Code Editor</h2>
        <div ref={editorRef} style={{height: 360, border:'1px solid #ddd'}} />
        <button onClick={askAgent} style={{marginTop:12}}>Ask Agent</button>
        <div style={{marginTop:12}}>
          <div><strong>Question:</strong> {question}</div>
          <div><strong>Rationale:</strong> {rationale}</div>
        </div>
      </div>
      <div>
        <h2>Whiteboard</h2>
        <canvas ref={canvasRef} width={600} height={360} style={{border:'1px solid #ddd'}} />
        <p style={{opacity:.7}}>Tip: click+drag to draw</p>
      </div>
    </div>
  )
}
