import React from 'react'

function MyPathway() {
  return (
    <div className="animate-fade-in">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white mb-2">My Pathway</h1>
        <p className="text-gray-400">
          Create and manage AI-powered conversation flows for your WhatsApp Business.
        </p>
      </div>
      
      <div className="card max-w-2xl">
        <h3 className="text-xl font-semibold text-white mb-4">AI Pathway Generator</h3>
        <p className="text-gray-400 mb-4">
          Generate intelligent conversation pathways using our AI assistant.
        </p>
        <a href="/api/generate-pathway" className="btn-primary">
          <i className="fas fa-magic mr-2"></i>
          Generate Pathway
        </a>
      </div>
    </div>
  )
}

export default MyPathway