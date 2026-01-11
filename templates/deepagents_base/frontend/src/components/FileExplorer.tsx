'use client'

import { useEffect, useState } from 'react'

interface FileExplorerProps {
  apiUrl: string
}

export function FileExplorer({ apiUrl }: FileExplorerProps) {
  const [files, setFiles] = useState<string[]>([])
  const [currentPath, setCurrentPath] = useState('/')
  const [selectedFile, setSelectedFile] = useState<string | null>(null)
  const [fileContent, setFileContent] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  const fetchFiles = async (path: string) => {
    setLoading(true)
    try {
      const response = await fetch(`${apiUrl}/api/v1/files?path=${encodeURIComponent(path)}`)
      if (response.ok) {
        const data = await response.json()
        setFiles(data)
      } else {
        setFiles([])
      }
    } catch (error) {
      console.error('Error fetching files:', error)
      setFiles([])
    } finally {
      setLoading(false)
    }
  }

  const fetchFileContent = async (path: string) => {
    try {
      const response = await fetch(`${apiUrl}/api/v1/files/read?path=${encodeURIComponent(path)}`)
      if (response.ok) {
        const data = await response.json()
        if (data.success) {
          setFileContent(data.content)
        } else {
          setFileContent(`Error: ${data.error}`)
        }
      }
    } catch (error) {
      setFileContent(`Error: ${error}`)
    }
  }

  useEffect(() => {
    fetchFiles(currentPath)
  }, [currentPath, apiUrl])

  const handleFileClick = (name: string) => {
    const fullPath = currentPath === '/' ? `/${name}` : `${currentPath}/${name}`

    // Check if it might be a directory (no extension or ends with /)
    if (!name.includes('.')) {
      setCurrentPath(fullPath)
      setSelectedFile(null)
      setFileContent(null)
    } else {
      setSelectedFile(fullPath)
      fetchFileContent(fullPath)
    }
  }

  const handleBack = () => {
    if (currentPath === '/') return
    const parts = currentPath.split('/')
    parts.pop()
    setCurrentPath(parts.join('/') || '/')
    setSelectedFile(null)
    setFileContent(null)
  }

  return (
    <div className="text-sm">
      {/* Path breadcrumb */}
      <div className="flex items-center space-x-1 mb-2 text-gray-500">
        <button
          onClick={() => { setCurrentPath('/'); setSelectedFile(null); setFileContent(null) }}
          className="hover:text-blue-600"
        >
          ~
        </button>
        {currentPath !== '/' && (
          <>
            <span>/</span>
            <span>{currentPath.slice(1)}</span>
          </>
        )}
      </div>

      {/* Back button */}
      {currentPath !== '/' && (
        <button
          onClick={handleBack}
          className="text-blue-600 hover:underline mb-2 block"
        >
          .. (back)
        </button>
      )}

      {/* File list */}
      {loading ? (
        <div className="text-gray-500">Loading...</div>
      ) : files.length === 0 ? (
        <div className="text-gray-500">Empty directory</div>
      ) : (
        <ul className="space-y-1">
          {files.map((file) => (
            <li key={file}>
              <button
                onClick={() => handleFileClick(file)}
                className={`w-full text-left px-2 py-1 rounded hover:bg-gray-100 ${
                  selectedFile?.endsWith(file) ? 'bg-blue-50' : ''
                }`}
              >
                {file.includes('.') ? '📄' : '📁'} {file}
              </button>
            </li>
          ))}
        </ul>
      )}

      {/* File content preview */}
      {selectedFile && fileContent !== null && (
        <div className="mt-4 p-2 bg-gray-50 rounded border">
          <div className="text-xs text-gray-500 mb-1">{selectedFile}</div>
          <pre className="text-xs overflow-x-auto max-h-40 overflow-y-auto whitespace-pre-wrap">
            {fileContent.slice(0, 2000)}
            {fileContent.length > 2000 && '...'}
          </pre>
        </div>
      )}
    </div>
  )
}
