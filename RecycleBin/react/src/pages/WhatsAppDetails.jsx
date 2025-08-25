import React from 'react'

function WhatsAppDetails() {
  return (
    <div className="animate-fade-in">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white mb-2">WhatsApp Account Details</h1>
        <p className="text-gray-400">
          View and manage your connected WhatsApp Business Account details and phone numbers.
        </p>
      </div>
      
      <div className="card max-w-2xl">
        <h3 className="text-xl font-semibold text-white mb-4">Account Management</h3>
        <p className="text-gray-400 mb-4">
          Detailed WhatsApp account management functionality will be available soon.
        </p>
        <a href="/api/manage-phones/2178958479219705" className="btn-primary">
          <i className="fab fa-whatsapp mr-2"></i>
          View Current Setup
        </a>
      </div>
    </div>
  )
}

export default WhatsAppDetails