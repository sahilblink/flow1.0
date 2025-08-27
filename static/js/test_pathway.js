class TestPathway {
    constructor() {
        this.flowchart = null;
        this.currentNodeId = null;
        this.conversationHistory = [];
        this.pathwayLog = [];
        this.stepCounter = 0;
        this.collectedVars = {}; // Store collected variables
        this.sessionId = null;
        this.flowchartId = null;
    }
    
    async init() {
        console.log('🚀 Initializing Test Pathway...');
        console.log('Window pathway data:', window.pathwayData);
        
        await this.loadFlowchartData();
        this.setupEventListeners();
        this.checkFlowchartAvailability();
        
        console.log('✅ Test Pathway initialization complete');
    }
    

    
    async loadFlowchartData() {
        // Get flowchart ID from pathway data or fallback
        this.flowchartId = window.pathwayData?.pathway_id || 'test-working-flowchart';
        console.log('Loading flowchart with ID:', this.flowchartId);
        
        try {
            // First check if flowchart data was passed directly from the template
            if (window.pathwayData?.flowchart_data && Object.keys(window.pathwayData.flowchart_data).length > 0) {
                console.log('Found flowchart data from template');
                this.flowchartData = window.pathwayData.flowchart_data;
                console.log('Loaded flowchart from template:', this.flowchartData);
                return;
            }
            
            // Try to load from localStorage (for unsaved flowcharts from Flow Builder)
            const storedFlowchart = localStorage.getItem('flowchartForTesting');
            if (storedFlowchart) {
                console.log('Found flowchart in localStorage');
                try {
                    this.flowchartData = JSON.parse(storedFlowchart);
                    console.log('Loaded flowchart from localStorage:', this.flowchartData);
                    return; // Exit early if localStorage data is valid
                } catch (e) {
                    console.warn('Invalid localStorage flowchart data, trying database');
                }
            }
            
            // Try to load from database using the correct API endpoint
            const response = await fetch(`/flowcharts/api/flowchart/${this.flowchartId}`);
            
            if (response.ok) {
                const data = await response.json();
                // Handle different response formats
                this.flowchartData = data.flowchart || data;
                console.log('Loaded flowchart from database:', this.flowchartData);
                return;
            } else {
                console.error('Failed to load flowchart from database, status:', response.status);
            }
            
            // Final fallback - try to get any saved flowchart
            const fallbackResponse = await fetch('/flowcharts/api/flowcharts');
            if (fallbackResponse.ok) {
                const fallbackData = await fallbackResponse.json();
                if (fallbackData.flowcharts && fallbackData.flowcharts.length > 0) {
                    // Use the first available flowchart
                    const firstFlowchart = fallbackData.flowcharts[0];
                    if (firstFlowchart.flowchart_json) {
                        this.flowchartData = JSON.parse(firstFlowchart.flowchart_json);
                        this.flowchartId = firstFlowchart.id;
                        console.log('Using fallback flowchart:', this.flowchartData);
                        return;
                    }
                }
            }
            
        } catch (error) {
            console.error('Error loading flowchart data:', error);
        }
        
        // If all else fails, set empty flowchart data
        console.warn('No flowchart data could be loaded');
        this.flowchartData = null;
    }
    
    async logMessage(sender, message, nodeId = null, responseType = 'dynamic') {
        if (!this.flowchartId) return;
        
        try {
            const response = await fetch('/api/log-message', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    flowchart_id: this.flowchartId,
                    sender: sender,
                    message: message,
                    node_id: nodeId,
                    response_type: responseType
                })
            });
            
            if (response.ok) {
                const data = await response.json();
                console.log('Logged message:', data.log_id);
            }
        } catch (error) {
            console.error('Error logging message:', error);
        }
    }
    

    
    setupEventListeners() {
        // Send message button
        document.getElementById('sendMessageBtn').addEventListener('click', () => {
            this.sendMessage();
        });
        
        // Enter key to send message
        document.getElementById('messageInput').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.sendMessage();
            }
        });
        
        // Reset chat button
        document.getElementById('resetChatBtn').addEventListener('click', () => {
            this.resetChat();
        });
        
        // Back to flow button
        document.getElementById('backToFlowBtn').addEventListener('click', () => {
            window.location.href = '/flow-builder';
        });
        
        // Modal buttons
        document.getElementById('goToFlowBuilder').addEventListener('click', () => {
            window.location.href = '/flow-builder';
        });
        
        document.getElementById('goToAiGenerator').addEventListener('click', () => {
            window.location.href = '/ai-generator';
        });
        
        // End session when page is closed
        window.addEventListener('beforeunload', () => {
            if (this.sessionId) {
                this.endSession();
            }
        });
    }
    
    checkFlowchartAvailability() {
        console.log('Checking flowchart availability:', this.flowchartData);
        
        if (!this.flowchartData) {
            console.log('No flowchart data found');
            this.showNoFlowchartModal();
            return;
        }
        
        // Handle different flowchart data structures
        let nodes = this.flowchartData.nodes;
        if (!nodes && this.flowchartData.flowchart) {
            nodes = this.flowchartData.flowchart.nodes;
        }
        if (!nodes && typeof this.flowchartData === 'string') {
            try {
                const parsed = JSON.parse(this.flowchartData);
                nodes = parsed.nodes;
                this.flowchartData = parsed;
            } catch (e) {
                console.error('Failed to parse flowchart JSON:', e);
            }
        }
        
        if (!nodes || nodes.length === 0) {
            console.log('No nodes found in flowchart data');
            this.showNoFlowchartModal();
            return;
        }
        
        // Ensure edges exist
        if (!this.flowchartData.edges) {
            this.flowchartData.edges = [];
        }
        
        console.log('Flowchart is valid, starting conversation with', nodes.length, 'nodes');
        
        // Set flowchart reference for backward compatibility
        this.flowchart = this.flowchartData;
        
        this.updateStats();
        this.startConversation();
    }
    
    showNoFlowchartModal() {
        document.getElementById('noFlowchartModal').classList.remove('hidden');
    }
    
    hideNoFlowchartModal() {
        document.getElementById('noFlowchartModal').classList.add('hidden');
    }
    
    updateStats() {
        if (!this.flowchartData || !this.flowchartData.nodes) return;
        
        document.getElementById('totalNodes').textContent = this.flowchartData.nodes.length;
        document.getElementById('currentStep').textContent = this.stepCounter;
    }
    
    startConversation() {
        // Find start node
        const startNode = this.flowchartData.nodes.find(node => node.data.isStart === true);
        if (!startNode) {
            // If no start node marked, use first node
            this.currentNodeId = this.flowchartData.nodes[0].id;
        } else {
            this.currentNodeId = startNode.id;
        }
        
        // Send initial bot message
        this.processCurrentNode(true);
    }
    
    async processCurrentNode(isInitial = false, userMessage = null) {
        const currentNode = this.flowchartData.nodes.find(node => node.id === this.currentNodeId);
        if (!currentNode) {
            console.error('Current node not found:', this.currentNodeId);
            return;
        }
        
        // Generate bot response from node prompt with user context
        const botResponse = this.generateBotResponse(currentNode.data.prompt, userMessage);
        
        // Add bot message to chat
        this.addMessage(botResponse, 'bot');
        
        // Log bot message to database
        await this.logMessage('assistant', botResponse, currentNode.id, 'dynamic');
        
        // Add to pathway log with awaited response
        this.addPathwayLogEntry(currentNode, isInitial, null, null, botResponse);
        
        // Update stats
        this.stepCounter++;
        this.updateStats();
        
        // Check if this is a terminal node (no outgoing edges)
        if (!this.hasOutgoingEdges(currentNode.id)) {
            this.addMessage("Thank you for using our service! This conversation has ended.", 'bot');
            this.addPathwayLogEntry({
                id: 'end',
                data: { name: 'End of Conversation', prompt: 'Conversation terminated - no more paths available' }
            }, false, 'Conversation End', null, 'Thank you for using our service! This conversation has ended.');
            this.disableInput();
        }
    }
    
    generateBotResponse(prompt, userMessage = null) {
        // Generate static response for Test Pathway (no LLM)
        if (!prompt) return "Hello! How can I help you today?";
        
        // Check if it's a structured prompt (with # headers)
        if (prompt.includes('# Background') || prompt.includes('#Background') || 
            prompt.includes('# Goal') || prompt.includes('#Goal') || 
            prompt.includes('# Tone') || prompt.includes('#Tone') ||
            prompt.includes('# Example') || prompt.includes('#Example')) {
            
            console.log('Parsing structured prompt:', prompt.substring(0, 100) + '...');
            const naturalResponse = this.parseStructuredPrompt(prompt);
            console.log('Generated natural response:', naturalResponse);
            return naturalResponse;
        }
        
        // If it's already a natural response, return as is
        return prompt;
    }
    
    parseStructuredPrompt(structuredPrompt) {
        // Extract sections from structured prompt
        const sections = {
            background: '',
            goal: '',
            tone: '',
            example: ''
        };
        
        const lines = structuredPrompt.split('\n');
        let currentSection = null;
        
        for (const line of lines) {
            const trimmed = line.trim();
            
            if (trimmed.startsWith('# Background') || trimmed.startsWith('#Background')) {
                currentSection = 'background';
                const content = trimmed.replace(/^#\s*Background[:\s]*/, '').trim();
                if (content) sections.background = content;
            } else if (trimmed.startsWith('# Goal') || trimmed.startsWith('#Goal')) {
                currentSection = 'goal';
                const content = trimmed.replace(/^#\s*Goal[:\s]*/, '').trim();
                if (content) sections.goal = content;
            } else if (trimmed.startsWith('# Tone') || trimmed.startsWith('#Tone')) {
                currentSection = 'tone';
                const content = trimmed.replace(/^#\s*Tone[:\s]*/, '').trim();
                if (content) sections.tone = content;
            } else if (trimmed.startsWith('# Example') || trimmed.startsWith('#Example')) {
                currentSection = 'example';
                const content = trimmed.replace(/^#\s*Example[:\s]*/, '').trim();
                if (content) sections.example = content;
            } else if (currentSection && trimmed && !trimmed.startsWith('#')) {
                // Continue adding content to current section
                if (sections[currentSection]) {
                    sections[currentSection] += ' ' + trimmed;
                } else {
                    sections[currentSection] = trimmed;
                }
            }
        }
        
        // Priority: Use Example first, then Goal, then Background
        let response = '';
        
        // 1. Check for Example section first (most natural)
        if (sections.example) {
            response = this.cleanExampleText(sections.example);
        }
        // 2. Use Goal if no example
        else if (sections.goal) {
            response = sections.goal;
        }
        // 3. Extract action from Background if no goal
        else if (sections.background) {
            response = this.extractActionFromBackground(sections.background);
        }
        // 4. Fallback
        else {
            response = "Hello! How can I help you today?";
        }
        
        // Apply tone modifications
        if (sections.tone) {
            response = this.applyToneToResponse(response, sections.tone);
        }
        
        return response;
    }
    
    cleanExampleText(exampleText) {
        // Remove quotes and clean up example text
        let cleaned = exampleText.replace(/^["']|["']$/g, '').trim();
        
        // Replace placeholder text like [Restaurant Name] with generic terms
        cleaned = cleaned.replace(/\[Restaurant Name\]/gi, 'our restaurant');
        cleaned = cleaned.replace(/\[Business Name\]/gi, 'our business');
        cleaned = cleaned.replace(/\[Company Name\]/gi, 'our company');
        
        return cleaned;
    }
    
    extractActionFromBackground(background) {
        // Extract actionable content from background context
        const actionWords = [
            'greet', 'welcome', 'present', 'provide', 'collect', 'confirm', 
            'process', 'handle', 'assist', 'help', 'guide', 'deliver'
        ];
        
        const sentences = background.split(/[.!?]+/);
        
        for (const sentence of sentences) {
            const lowerSentence = sentence.toLowerCase();
            if (actionWords.some(word => lowerSentence.includes(word))) {
                // Found an actionable sentence, convert to direct speech
                let actionSentence = sentence.trim();
                
                // Convert third person to first person
                actionSentence = actionSentence.replace(/\bwe need to\b/gi, "I'll help you");
                actionSentence = actionSentence.replace(/\bwe want to\b/gi, "I'd like to");
                actionSentence = actionSentence.replace(/\bwe should\b/gi, "Let me");
                actionSentence = actionSentence.replace(/\bthe customer\b/gi, "you");
                
                if (actionSentence.length > 10) {
                    return actionSentence;
                }
            }
        }
        
        return "Hello! How can I assist you today?";
    }
    
    applyToneToResponse(response, tone) {
        const toneLower = tone.toLowerCase();
        
        if (toneLower.includes('friendly') || toneLower.includes('warm')) {
            return this.makeFriendly(response);
        } else if (toneLower.includes('professional')) {
            return this.makeProfessional(response);
        } else if (toneLower.includes('empathetic') || toneLower.includes('caring')) {
            return this.makeEmpathetic(response);
        } else if (toneLower.includes('enthusiastic') || toneLower.includes('exciting')) {
            return this.makeEnthusiastic(response);
        }
        
        return response;
    }
    
    makeFriendly(response) {
        // Don't add greeting if response already starts with one
        if (response.toLowerCase().startsWith('hi') || response.toLowerCase().startsWith('hello') || response.toLowerCase().startsWith('hey')) {
            return response;
        }
        
        const friendlyStarters = [
            "Hi there! ",
            "Hello! ",
            "Hey! ",
            "Great to connect with you! "
        ];
        
        const starter = friendlyStarters[Math.floor(Math.random() * friendlyStarters.length)];
        return starter + response;
    }
    
    makeProfessional(response) {
        // Ensure proper punctuation and formal tone
        if (!response.endsWith('.') && !response.endsWith('!') && !response.endsWith('?')) {
            response += '.';
        }
        
        // Add professional courtesy if not present
        if (!response.toLowerCase().includes('please') && !response.toLowerCase().includes('thank you')) {
            return "Thank you for contacting us. " + response;
        }
        
        return response;
    }
    
    makeEmpathetic(response) {
        // Don't modify if already empathetic
        if (response.toLowerCase().includes('understand') || response.toLowerCase().includes('appreciate') || response.toLowerCase().includes('here to help')) {
            return response;
        }
        
        const empatheticStarters = [
            "I understand you're looking for assistance. ",
            "I'm here to help you with that. ",
            "I appreciate you reaching out. "
        ];
        
        const starter = empatheticStarters[Math.floor(Math.random() * empatheticStarters.length)];
        return starter + response;
    }
    
    makeEnthusiastic(response) {
        // Add excitement without being overwhelming
        if (!response.includes('!') && !response.toLowerCase().includes('excited') && !response.toLowerCase().includes('great')) {
            return "Great! " + response;
        }
        
        return response;
    }
    
    async sendMessage() {
        const messageInput = document.getElementById('messageInput');
        const message = messageInput.value.trim();
        
        if (!message) return;
        
        // Add user message to chat
        this.addMessage(message, 'user');
        
        // Log user message to database
        await this.logMessage('user', message, this.currentNodeId, 'user_input');
        
        // Clear input
        messageInput.value = '';
        
        // Process user input and determine next node
        await this.processUserInput(message);
    }
    
    async processUserInput(userMessage) {
        // Find outgoing edges from current node
        const outgoingEdges = this.flowchartData.edges.filter(edge => edge.source === this.currentNodeId);
        
        if (outgoingEdges.length === 0) {
            // No outgoing edges - conversation ends
            this.addMessage("Thank you for chatting with us! This conversation has ended.", 'bot');
            this.disableInput();
            return;
        }
        
        // If only one edge, follow it
        if (outgoingEdges.length === 1) {
            await this.followEdge(outgoingEdges[0], userMessage);
            return;
        }
        
        // Multiple edges - try to find best match
        const bestEdge = this.findBestMatchingEdge(outgoingEdges, userMessage);
        if (bestEdge) {
            await this.followEdge(bestEdge, userMessage);
        } else {
            // Default to first edge if no good match
            await this.followEdge(outgoingEdges[0], userMessage);
        }
    }
    
    findBestMatchingEdge(edges, userMessage) {
        // Enhanced semantic matching based on edge labels
        const lowerMessage = userMessage.toLowerCase();
        const messageAsNumber = parseFloat(userMessage.trim());
        
        for (const edge of edges) {
            if (edge.data && edge.data.label) {
                const edgeLabel = edge.data.label.toLowerCase();
                
                // Handle age-based conditions with numerical comparison
                if (!isNaN(messageAsNumber)) {
                    // Check for age-related conditions
                    if (edgeLabel.includes('age')) {
                        // Pattern: "if age is under X" or "if age is less than X"
                        const underMatch = edgeLabel.match(/(?:under|less than|below)\s*(\d+)/);
                        if (underMatch) {
                            const threshold = parseInt(underMatch[1]);
                            if (messageAsNumber < threshold) {
                                return edge;
                            }
                        }
                        
                        // Pattern: "if age is over X" or "if age is more than X" or "if age is above X"
                        const overMatch = edgeLabel.match(/(?:over|more than|above|greater than)\s*(\d+)/);
                        if (overMatch) {
                            const threshold = parseInt(overMatch[1]);
                            if (messageAsNumber > threshold) {
                                return edge;
                            }
                        }
                        
                        // Pattern: "if age is X or more" or "if age is X+"
                        const orMoreMatch = edgeLabel.match(/(\d+)\s*(?:or more|\+|and above)/);
                        if (orMoreMatch) {
                            const threshold = parseInt(orMoreMatch[1]);
                            if (messageAsNumber >= threshold) {
                                return edge;
                            }
                        }
                        
                        // Pattern: "if age is X or less" or "if age is X-"
                        const orLessMatch = edgeLabel.match(/(\d+)\s*(?:or less|-|and below)/);
                        if (orLessMatch) {
                            const threshold = parseInt(orLessMatch[1]);
                            if (messageAsNumber <= threshold) {
                                return edge;
                            }
                        }
                        
                        // Pattern: "if age is between X and Y"
                        const betweenMatch = edgeLabel.match(/between\s*(\d+)\s*and\s*(\d+)/);
                        if (betweenMatch) {
                            const min = parseInt(betweenMatch[1]);
                            const max = parseInt(betweenMatch[2]);
                            if (messageAsNumber >= min && messageAsNumber <= max) {
                                return edge;
                            }
                        }
                    }
                }
                
                // Direct label matching - check if user message contains words from edge label
                const edgeWords = edgeLabel.split(' ').filter(word => word.length > 2);
                let matchScore = 0;
                
                for (const word of edgeWords) {
                    if (lowerMessage.includes(word)) {
                        matchScore++;
                    }
                }
                
                // If significant match, return this edge
                if (matchScore > 0) {
                    return edge;
                }
                
                // Fallback to semantic matching
                if (edgeLabel.includes('yes') && (lowerMessage.includes('yes') || lowerMessage.includes('sure') || lowerMessage.includes('ok') || lowerMessage.includes('yeah'))) {
                    return edge;
                }
                if (edgeLabel.includes('no') && (lowerMessage.includes('no') || lowerMessage.includes('nope') || lowerMessage.includes('not'))) {
                    return edge;
                }
                if (edgeLabel.includes('help') && lowerMessage.includes('help')) {
                    return edge;
                }
                if (edgeLabel.includes('info') && (lowerMessage.includes('info') || lowerMessage.includes('information'))) {
                    return edge;
                }
                if (edgeLabel.includes('price') && (lowerMessage.includes('price') || lowerMessage.includes('cost') || lowerMessage.includes('payment'))) {
                    return edge;
                }
                if (edgeLabel.includes('support') && (lowerMessage.includes('support') || lowerMessage.includes('problem') || lowerMessage.includes('issue'))) {
                    return edge;
                }
                if (edgeLabel.includes('return') && (lowerMessage.includes('return') || lowerMessage.includes('refund'))) {
                    return edge;
                }
                if (edgeLabel.includes('inquiry') && (lowerMessage.includes('inquiry') || lowerMessage.includes('question') || lowerMessage.includes('ask'))) {
                    return edge;
                }
            }
        }
        
        return null;
    }
    
    async followEdge(edge, userMessage) {
        // Extract variables from current node before transitioning
        const currentNode = this.flowchartData.nodes.find(node => node.id === this.currentNodeId);
        if (currentNode && currentNode.data && currentNode.data.extractVars) {
            const varKey = currentNode.data.extractVars;
            this.collectedVars[varKey] = userMessage;
            this.updateVariablesDisplay();
        }
        
        // Update current node
        this.currentNodeId = edge.target;
        
        // Add edge to pathway log
        this.addPathwayLogEntry(null, false, edge.data.label || 'Default', userMessage);
        
        // Process the new current node with user context
        await this.processCurrentNode(false, userMessage);
    }
    
    hasOutgoingEdges(nodeId) {
        return this.flowchartData.edges.some(edge => edge.source === nodeId);
    }
    
    addMessage(text, type) {
        const chatMessages = document.getElementById('chatMessages');
        const messageDiv = document.createElement('div');
        messageDiv.className = `flex ${type === 'user' ? 'justify-end' : 'justify-start'}`;
        
        const messageContent = document.createElement('div');
        messageContent.className = `max-w-xs lg:max-w-md px-4 py-2 rounded-lg ${
            type === 'user' 
                ? 'bg-blue-600 text-white' 
                : 'bg-gray-700 text-white'
        }`;
        
        const messageText = document.createElement('p');
        messageText.textContent = text;
        messageContent.appendChild(messageText);
        
        const timestamp = document.createElement('span');
        timestamp.className = 'text-xs opacity-70 mt-1 block';
        timestamp.textContent = new Date().toLocaleTimeString();
        messageContent.appendChild(timestamp);
        
        messageDiv.appendChild(messageContent);
        chatMessages.appendChild(messageDiv);
        
        // Scroll to bottom
        chatMessages.scrollTop = chatMessages.scrollHeight;
        
        // Add to conversation history
        this.conversationHistory.push({
            text: text,
            type: type,
            timestamp: new Date().toISOString()
        });
    }
    
    addPathwayLogEntry(node, isInitial = false, pathwayChosen = null, userMessage = null, botResponse = null) {
        const pathwayLogContent = document.getElementById('pathwayLogContent');
        const logEntry = document.createElement('div');
        logEntry.className = 'bg-gray-700 rounded-lg p-3 border border-gray-600';
        
        if (isInitial) {
            logEntry.innerHTML = `
                <div class="flex items-center space-x-2 mb-2">
                    <div class="w-2 h-2 bg-green-500 rounded-full"></div>
                    <span class="text-sm font-medium text-white">Conversation Started</span>
                </div>
                <div class="text-xs text-gray-300">
                    <strong>Node:</strong> ${node.data.name || node.id}
                </div>
                <div class="text-xs text-gray-300 mt-1">
                    <strong>Response:</strong> ${botResponse || 'Processing...'}
                </div>
            `;
        } else if (pathwayChosen) {
            logEntry.innerHTML = `
                <div class="flex items-center space-x-2 mb-2">
                    <div class="w-2 h-2 bg-blue-500 rounded-full"></div>
                    <span class="text-sm font-medium text-white">Pathway Chosen</span>
                </div>
                <div class="text-xs text-gray-300">
                    <strong>User said:</strong> "${userMessage}"
                </div>
                <div class="text-xs text-gray-300 mt-1">
                    <strong>Path:</strong> ${pathwayChosen}
                </div>
            `;
        } else if (node) {
            logEntry.innerHTML = `
                <div class="flex items-center space-x-2 mb-2">
                    <div class="w-2 h-2 bg-purple-500 rounded-full"></div>
                    <span class="text-sm font-medium text-white">Node Processed</span>
                </div>
                <div class="text-xs text-gray-300">
                    <strong>Node:</strong> ${node.data.name || node.id}
                </div>
                <div class="text-xs text-gray-300 mt-1">
                    <strong>Response:</strong> ${botResponse || 'Processing...'}
                </div>
            `;
        }
        
        pathwayLogContent.appendChild(logEntry);
        
        // Scroll to bottom
        pathwayLogContent.scrollTop = pathwayLogContent.scrollHeight;
        
        // Add to pathway log
        this.pathwayLog.push({
            node: node,
            pathwayChosen: pathwayChosen,
            userMessage: userMessage,
            botResponse: botResponse,
            timestamp: new Date().toISOString()
        });
    }
    
    resetChat() {
        // Clear chat messages
        document.getElementById('chatMessages').innerHTML = '';
        
        // Clear pathway log
        document.getElementById('pathwayLogContent').innerHTML = '';
        
        // Clear collected variables
        this.collectedVars = {};
        this.updateVariablesDisplay();
        
        // Reset state
        this.conversationHistory = [];
        this.pathwayLog = [];
        this.stepCounter = 0;
        this.currentNodeId = null;
        
        // Enable input
        this.enableInput();
        
        // Scroll to top of chat container
        document.getElementById('chatMessages').scrollTop = 0;
        
        // Restart conversation
        this.startConversation();
    }
    
    disableInput() {
        document.getElementById('messageInput').disabled = true;
        document.getElementById('sendMessageBtn').disabled = true;
        document.getElementById('messageInput').placeholder = 'Conversation ended';
    }
    
    enableInput() {
        document.getElementById('messageInput').disabled = false;
        document.getElementById('sendMessageBtn').disabled = false;
        document.getElementById('messageInput').placeholder = 'Type your message...';
    }
    
    updateVariablesDisplay() {
        const variablesContainer = document.getElementById('collectedVariables');
        
        if (Object.keys(this.collectedVars).length === 0) {
            variablesContainer.innerHTML = '<div class="text-sm text-gray-400">No variables collected yet</div>';
            return;
        }
        
        let variablesHTML = '';
        for (const [key, value] of Object.entries(this.collectedVars)) {
            variablesHTML += `
                <div class="bg-gray-600 rounded-lg p-2 border border-gray-500">
                    <div class="text-xs text-gray-300 font-medium">${key}:</div>
                    <div class="text-sm text-white">${value}</div>
                </div>
            `;
        }
        
        variablesContainer.innerHTML = variablesHTML;
    }
}

// Initialize Test Pathway when DOM is loaded
document.addEventListener('DOMContentLoaded', async function() {
    const testPathway = new TestPathway();
    await testPathway.init();
});