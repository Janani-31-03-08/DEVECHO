import React from 'react'
import { Route, Routes } from 'react-router-dom'
import MainLayout from './layouts/MainLayout.jsx'
import Dashboard from './pages/Dashboard.jsx'
import KnowledgeVault from './pages/KnowledgeVault.jsx'
import ChatWithEcho from './pages/ChatWithEcho.jsx'
import KnowledgeGraph from './pages/KnowledgeGraph.jsx'
import DecisionTimeline from './pages/DecisionTimeline.jsx'
import DecisionMemory from './pages/DecisionMemory.jsx'
import CompatibilityIntelligence from './pages/CompatibilityIntelligence.jsx'
import IntelligenceCenter from './pages/IntelligenceCenter.jsx'
import Settings from './pages/Settings.jsx'

export default function App() {
  return (
    <MainLayout>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/vault" element={<KnowledgeVault />} />
        <Route path="/chat" element={<ChatWithEcho />} />
        <Route path="/graph" element={<KnowledgeGraph />} />
        <Route path="/decisions" element={<DecisionTimeline />} />
        <Route path="/decision-memory" element={<DecisionMemory />} />
        <Route path="/compatibility" element={<CompatibilityIntelligence />} />
        <Route path="/intelligence" element={<IntelligenceCenter />} />
        <Route path="/settings" element={<Settings />} />
      </Routes>
    </MainLayout>
  )
}
