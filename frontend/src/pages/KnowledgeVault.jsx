import React, { useEffect, useRef, useState } from 'react'
import { documentsApi, knowledgeApi } from '../api/services.js'

const ALLOWED_EXTENSIONS = ['.pdf', '.docx', '.txt']

function formatBytes(bytes) {
  if (!bytes && bytes !== 0) return ''
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export default function KnowledgeVault() {
  const [documents, setDocuments] = useState([])
  const [searchResults, setSearchResults] = useState(null)
  const [query, setQuery] = useState('')
  const [selectedFile, setSelectedFile] = useState(null)
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [deletingId, setDeletingId] = useState(null)
  const [errorMsg, setErrorMsg] = useState('')
  const [successMsg, setSuccessMsg] = useState('')
  const fileInputRef = useRef(null)

  const loadDocuments = async () => {
    setLoading(true)
    setErrorMsg('')
    try {
      const data = await documentsApi.list()
      setDocuments(Array.isArray(data) ? data : [])
    } catch (err) {
      setErrorMsg(err.message || 'Failed to load documents from backend.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadDocuments()
  }, [])

  const handleFileChange = (e) => {
    setErrorMsg('')
    setSuccessMsg('')
    const file = e.target.files?.[0]
    if (!file) return

    const lower = file.name.toLowerCase()
    const isValid = ALLOWED_EXTENSIONS.some((ext) => lower.endsWith(ext))
    if (!isValid) {
      setSelectedFile(null)
      setErrorMsg('Unsupported file type. Please select a PDF, DOCX, or TXT file.')
      e.target.value = ''
      return
    }
    setSelectedFile(file)
  }

  const handleConfirmUpload = async () => {
    if (!selectedFile) return
    setUploading(true)
    setErrorMsg('')
    setSuccessMsg('')
    try {
      const res = await documentsApi.upload(selectedFile)
      setSuccessMsg(
        `Uploaded "${res.document?.filename || selectedFile.name}" (${res.chunks_stored} chunks, ${res.knowledge_units_created} knowledge units).`
      )
      setSelectedFile(null)
      if (fileInputRef.current) fileInputRef.current.value = ''
      await loadDocuments()
    } catch (err) {
      setErrorMsg(err.message || 'Document upload failed.')
    } finally {
      setUploading(false)
    }
  }

  const handleSearch = async (e) => {
    e.preventDefault()
    const trimmed = query.trim()
    if (!trimmed) {
      setSearchResults(null)
      return
    }
    setErrorMsg('')
    try {
      const res = await knowledgeApi.search(trimmed, 5)
      setSearchResults(res.results || [])
    } catch (err) {
      setErrorMsg(err.message || 'Semantic search failed.')
    }
  }

  const handleDelete = async (doc) => {
    const confirmed = window.confirm(
      `Are you sure you want to delete "${doc.filename}"? This will remove its database record and vector embeddings.`
    )
    if (!confirmed) return

    setDeletingId(doc.id)
    setErrorMsg('')
    setSuccessMsg('')
    try {
      await documentsApi.remove(doc.id)
      setSuccessMsg(`Deleted "${doc.filename}" successfully.`)
      await loadDocuments()
    } catch (err) {
      setErrorMsg(err.message || `Failed to delete "${doc.filename}".`)
    } finally {
      setDeletingId(null)
    }
  }

  return (
    <div>
      <div
        className="page-header"
        style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12 }}
      >
        <div>
          <h1>Knowledge Vault</h1>
          <p>Upload and search engineering documents stored in the FastAPI backend.</p>
        </div>

        <div>
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.docx,.txt"
            style={{ display: 'none' }}
            onChange={handleFileChange}
          />
          <button
            className="btn-primary"
            disabled={uploading}
            onClick={() => fileInputRef.current?.click()}
          >
            📤 Upload Document
          </button>
        </div>
      </div>

      {errorMsg && (
        <div className="list-item" style={{ marginBottom: 14, borderColor: '#d9534f', color: '#a94442' }}>
          ⚠️ {errorMsg}
        </div>
      )}

      {successMsg && (
        <div className="list-item" style={{ marginBottom: 14, borderColor: '#5cb85c', color: '#2e6b2e' }}>
          ✅ {successMsg}
        </div>
      )}

      {selectedFile && (
        <div className="card" style={{ marginBottom: 16 }}>
          <h3>Ready to Upload</h3>
          <p style={{ fontSize: 13, marginBottom: 12 }}>
            <strong>{selectedFile.name}</strong> ({formatBytes(selectedFile.size)})
          </p>
          <div style={{ display: 'flex', gap: 10 }}>
            <button className="btn-primary" disabled={uploading} onClick={handleConfirmUpload}>
              {uploading ? 'Uploading...' : 'Confirm Upload'}
            </button>
            <button
              className="btn-primary"
              style={{ opacity: 0.7 }}
              disabled={uploading}
              onClick={() => {
                setSelectedFile(null)
                if (fileInputRef.current) fileInputRef.current.value = ''
              }}
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      <form onSubmit={handleSearch} style={{ display: 'flex', gap: 10, marginBottom: 16 }}>
        <input
          className="input-field"
          placeholder="Semantic search across indexed knowledge..."
          value={query}
          onChange={(e) => {
            setQuery(e.target.value)
            if (!e.target.value.trim()) setSearchResults(null)
          }}
        />
        <button type="submit" className="btn-primary">
          Search
        </button>
      </form>

      {searchResults !== null ? (
        <div className="card" style={{ marginBottom: 16 }}>
          <h3>Search Results ({searchResults.length})</h3>
          <ul className="list-stack">
            {searchResults.map((r, idx) => (
              <li className="list-item" key={idx}>
                <strong>{r.filename || `Document #${r.document_id}`}</strong>
                {r.text}
              </li>
            ))}
            {searchResults.length === 0 && (
              <li className="list-item">No matching knowledge chunks found.</li>
            )}
          </ul>
        </div>
      ) : null}

      <div className="card">
        <h3>Stored Documents ({documents.length})</h3>
        {loading ? (
          <p className="list-item">⏳ Loading documents...</p>
        ) : (
          <ul className="list-stack">
            {documents.map((doc) => (
              <li
                className="list-item"
                key={doc.id}
                style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12 }}
              >
                <div>
                  <strong>{doc.filename}</strong>
                  Type: {doc.file_type} • {doc.chunk_count} chunks • {formatBytes(doc.file_size)} • Status: {doc.status}
                </div>
                <button
                  className="btn-primary"
                  style={{ padding: '6px 12px', fontSize: 12 }}
                  disabled={deletingId === doc.id}
                  onClick={() => handleDelete(doc)}
                >
                  {deletingId === doc.id ? 'Deleting...' : '🗑️ Delete'}
                </button>
              </li>
            ))}
            {documents.length === 0 && (
              <li className="list-item">No documents uploaded yet.</li>
            )}
          </ul>
        )}
      </div>
    </div>
  )
}
