// Main JavaScript file for Hello World Flask App

document.addEventListener('DOMContentLoaded', function() {
    console.log('Hello World Flask App loaded successfully!');
    
    // Get DOM elements
    const helloBtn = document.getElementById('helloBtn');
    const apiBtn = document.getElementById('apiBtn');
    const messageArea = document.getElementById('messageArea');
    
    // Array of fun Hello World messages
    const helloMessages = [
        "Hello World! 🌍",
        "¡Hola Mundo! 🌎",
        "Bonjour le Monde! 🌏",
        "Hallo Welt! 🌐",
        "Ciao Mondo! 🌟",
        "こんにちは世界! 🗾",
        "Привет мир! 🌏",
        "Hello Universe! 🚀"
    ];
    
    let messageCount = 0;
    
    // Function to create and display a message
    function showMessage(message, type = 'primary', icon = 'message-circle') {
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
        alertDiv.innerHTML = `
            <i data-feather="${icon}" class="me-2"></i>
            <strong>${message}</strong>
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        // Clear previous messages if there are too many
        if (messageArea.children.length > 2) {
            messageArea.removeChild(messageArea.firstChild);
        }
        
        messageArea.appendChild(alertDiv);
        
        // Replace feather icons in the new element
        feather.replace();
        
        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            if (alertDiv.parentNode) {
                alertDiv.classList.remove('show');
                setTimeout(() => {
                    if (alertDiv.parentNode) {
                        alertDiv.remove();
                    }
                }, 150);
            }
        }, 5000);
    }
    
    // Handle Hello Button click
    helloBtn.addEventListener('click', function() {
        const randomMessage = helloMessages[Math.floor(Math.random() * helloMessages.length)];
        messageCount++;
        
        showMessage(`${randomMessage} (Message #${messageCount})`, 'primary', 'smile');
        
        // Add some visual feedback
        this.classList.add('btn-primary');
        this.classList.remove('btn-outline-primary');
        
        setTimeout(() => {
            this.classList.remove('btn-primary');
            this.classList.add('btn-outline-primary');
        }, 200);
        
        console.log('Hello button clicked!', randomMessage);
    });
    
    // Handle API Button click
    apiBtn.addEventListener('click', function() {
        // Show loading state
        const originalText = this.innerHTML;
        this.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Loading...';
        this.disabled = true;
        
        // Fetch from Flask API
        fetch('/api/hello')
            .then(response => response.json())
            .then(data => {
                showMessage(`${data.message} 🎉`, 'success', 'server');
                console.log('API Response:', data);
            })
            .catch(error => {
                showMessage('Error connecting to API! 😞', 'danger', 'alert-triangle');
                console.error('API Error:', error);
            })
            .finally(() => {
                // Restore button state
                this.innerHTML = originalText;
                this.disabled = false;
                feather.replace();
            });
    });
    
    // Add some interactive hover effects
    const buttons = document.querySelectorAll('.btn');
    buttons.forEach(button => {
        button.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-2px)';
        });
        
        button.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
        });
    });
    
    // Welcome message on load
    setTimeout(() => {
        showMessage('Welcome to the Hello World Flask App! Try clicking the buttons above.', 'info', 'info');
    }, 1000);
    
    // Add keyboard shortcuts
    document.addEventListener('keydown', function(e) {
        if (e.key === 'h' && e.ctrlKey) {
            e.preventDefault();
            helloBtn.click();
        } else if (e.key === 'a' && e.ctrlKey) {
            e.preventDefault();
            apiBtn.click();
        }
    });
    
    console.log('Keyboard shortcuts: Ctrl+H for Hello, Ctrl+A for API');
});

// Add some fun console messages
console.log(`
🌟 Hello World Flask App 🌟
━━━━━━━━━━━━━━━━━━━━━━━━━━━
📱 Responsive Design
🎨 Bootstrap Dark Theme  
🚀 Flask Backend
✨ Interactive Frontend
━━━━━━━━━━━━━━━━━━━━━━━━━━━
Happy coding! 👨‍💻👩‍💻
`);
