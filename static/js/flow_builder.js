// FlowchartBuilder JavaScript - Vanilla JS Implementation
class FlowchartBuilder {
    constructor() {
        console.log('FlowchartBuilder constructor triggered');

        // Wait for DOM to be ready before proceeding
        if (document.readyState === 'loading') {
            console.log('DOM still loading, waiting for DOMContentLoaded...');
            document.addEventListener('DOMContentLoaded', () => {
                console.log('DOM ready, initializing FlowchartBuilder...');
                this.initializeBuilder();
            });
            return;
        } else {
            console.log('DOM already ready, initializing FlowchartBuilder immediately...');
            this.initializeBuilder();
        }
    }

    initializeBuilder() {
        this.nodes = [];
        this.edges = [];
        this.nodeIdCounter = 1;
        this.edgeIdCounter = 1;
        this.selectedNode = null;
        this.draggedNode = null;
        this.selectedNodeId = null;
        this.zoom = 1;
        this.panX = 0;
        this.panY = 0;
        this.isPanning = false;
        this.isShiftPressed = false;
        this.panStart = { x: 0, y: 0 };
        this.lastPanX = 0;
        this.lastPanY = 0;
        this.hasUnsavedChanges = false; // Track unsaved changes
        this.isDragging = false; // Track if any node is being dragged
        this.isFirstLoad = true; // Track first load for Bland AI approach
        this.isSaved = false; // Track saved state for UI indicator

        // Edge creation state
        this.isCreatingEdge = false;
        this.edgeStart = null;
        this.tempEdge = null;
        this.currentEdgeEditing = null;

        this.canvas = document.getElementById('flowchartCanvas');
        this.svg = document.getElementById('connectionsSvg');

        if (!this.canvas) {
            console.error('Canvas element not found!');
            return;
        }

        if (!this.svg) {
            console.error('SVG element not found!');
            return;
        }

        console.log('Canvas found:', this.canvas);
        console.log('SVG found:', this.svg);

        // Create arrow markers for edges
        this.createArrowMarker();

        // Extract pathway ID from URL or use global variable
        this.initializePathwayId();

        this.initializeEventListeners();

        // Initialize save button state
        this.updateSaveButtonState();

        // Try to load saved flowchart from database
        this.loadSavedFlowchartFromDatabase().then(savedFlowchartLoaded => {
            if (savedFlowchartLoaded) {
                // Mark as loaded to prevent createInitialNodes from running
                window.aiGeneratedFlowchartLoaded = true;
                console.log('✅ Flowchart loaded successfully, marked as aiGeneratedFlowchartLoaded');
                return; // Exit early, don't create initial nodes
            } else {
                // Only create initial nodes if no pathway ID exists
                if (!this.pathwayId) {
                    console.log('No pathway ID and no flowchart loaded, creating initial nodes as fallback');
                    this.createInitialNodes();
                } else {
                    console.log('📝 No flowchart data found for this pathway ID');
                }
            }
        }).catch(error => {
            console.error('Error loading saved flowchart:', error);
            // Only create initial nodes if no pathway ID exists
            if (!this.pathwayId) {
                console.log('Error occurred and no pathway ID, creating initial nodes as fallback');
                this.createInitialNodes();
            } else {
                console.log('Error occurred but pathway ID exists, showing empty canvas');
            }
        });

        this.updateCounters();

        // Convert existing edges to new format
        this.convertAllEdges();

        // Initialize AI Generator button
        this.initializeAIGeneratorButton();

        // Initialize Test Pathway button
        this.initializeTestPathwayButton();

        // Initialize Save button
        this.initializeSaveButton();

        // Initialize Clear button
        this.initializeClearButton();

        // Initialize Top Bar Buttons
        this.initializeTopBarButtons();

        // Add page onunload warning for unsaved changes
        this.initializeUnsavedChangesWarning();

        // Auto-center the view after initialization
        this.autoCenterOnLoad();
    }

    initializeEventListeners() {
        console.log('Initializing event listeners...');

        // WABA dropdown change detection
        this.initializeWABAChangeDetection();

        // Add Node Drawer - with null checks
        const addNodeBtn = document.getElementById('addNodeBtn');
        if (addNodeBtn) addNodeBtn.addEventListener('click', () => this.showAddNodeDrawer());

        const closeAddNodeDrawer = document.getElementById('closeAddNodeDrawer');
        if (closeAddNodeDrawer) closeAddNodeDrawer.addEventListener('click', () => this.hideAddNodeDrawer());

        const drawerOverlay = document.getElementById('drawerOverlay');
        if (drawerOverlay) drawerOverlay.addEventListener('click', () => this.hideAddNodeDrawer());

        // Node Editor Drawer - updated to use drawer-based IDs
        const closeNodeEditorDrawer = document.getElementById('closeNodeEditorDrawer');
        if (closeNodeEditorDrawer) closeNodeEditorDrawer.addEventListener('click', () => this.hideNodeEditorDrawer());

        const nodeEditorOverlay = document.getElementById('nodeEditorOverlay');
        if (nodeEditorOverlay) nodeEditorOverlay.addEventListener('click', () => this.hideNodeEditorDrawer());

        const saveNodeEdit = document.getElementById('saveNodeEdit');
        if (saveNodeEdit) saveNodeEdit.addEventListener('click', () => this.saveNodeEdit());

        // JSON Preview Modal - keeping as modal since it's still modal-based
        const viewJsonBtn = document.getElementById('viewJsonBtn');
        if (viewJsonBtn) viewJsonBtn.addEventListener('click', () => this.showJsonPreview());

        const closeJsonPreviewModal = document.getElementById('closeJsonPreviewModal');
        if (closeJsonPreviewModal) closeJsonPreviewModal.addEventListener('click', () => this.hideJsonPreviewModal());

        const copyJsonBtn = document.getElementById('copyJsonBtn');
        if (copyJsonBtn) copyJsonBtn.addEventListener('click', () => this.copyJsonToClipboard());

        const exportJsonBtn = document.getElementById('exportJsonBtn');
        if (exportJsonBtn) exportJsonBtn.addEventListener('click', () => this.exportJsonFile());

        // Top Bar Buttons
        // Note: saveFlowchartBtn is handled by initializeSaveButton() to avoid duplicate listeners

        // Test Pathway button is now handled by initializeTestPathwayButton()

        const updatePathwayBtn = document.getElementById('updatePathwayBtn');
        if (updatePathwayBtn) updatePathwayBtn.addEventListener('click', () => this.updatePathway());

        const aiGeneratorBtn = document.getElementById('aiGeneratorBtn');
        if (aiGeneratorBtn) aiGeneratorBtn.addEventListener('click', () => this.openAIGenerator());

        // Canvas Controls
        const zoomInBtn = document.getElementById('zoomInBtn');
        if (zoomInBtn) zoomInBtn.addEventListener('click', () => this.zoomIn());

        const zoomOutBtn = document.getElementById('zoomOutBtn');
        if (zoomOutBtn) zoomOutBtn.addEventListener('click', () => this.zoomOut());

        const resetZoomBtn = document.getElementById('resetZoomBtn');
        if (resetZoomBtn) resetZoomBtn.addEventListener('click', () => this.resetZoom());

        const centerViewBtn = document.getElementById('centerViewBtn');
        if (centerViewBtn) centerViewBtn.addEventListener('click', () => this.centerView());

        // Node Type Cards
        document.querySelectorAll('.node-type-card').forEach(card => {
            card.addEventListener('click', () => {
                const nodeType = card.dataset.type;
                this.addNodeFromLibrary(nodeType);
                this.hideAddNodeDrawer();
            });
        });

        // Search functionality
        const nodeSearchInput = document.getElementById('nodeSearchInput');
        if (nodeSearchInput) {
            nodeSearchInput.addEventListener('input', (e) => {
                this.filterNodeTypes(e.target.value);
            });
        }

        // Variable extraction functionality
        const extractVariablesToggle = document.getElementById('extractVariablesToggle');
        if (extractVariablesToggle) {
            extractVariablesToggle.addEventListener('change', (e) => {
                this.toggleVariablesPanel(e.target.checked);
            });
        }

        const addVariableBtn = document.getElementById('addVariableBtn');
        if (addVariableBtn) {
            addVariableBtn.addEventListener('click', () => {
                this.addVariable();
            });
        }

        const toggleAdvancedSettings = document.getElementById('toggleAdvancedSettings');
        if (toggleAdvancedSettings) {
            toggleAdvancedSettings.addEventListener('click', () => {
                this.toggleAdvancedSettings();
            });
        }

        const extractionPromptSelect = document.getElementById('extractionPromptSelect');
        if (extractionPromptSelect) {
            extractionPromptSelect.addEventListener('change', (e) => {
                this.handleExtractionPromptChange(e.target.value);
            });
        }

        // Edge condition functionality
        const addConditionBtn = document.getElementById('addConditionBtn');
        if (addConditionBtn) {
            addConditionBtn.addEventListener('click', () => {
                this.addCondition();
            });
        }

        const toggleAdvancedTab = document.getElementById('toggleAdvancedTab');
        if (toggleAdvancedTab) {
            toggleAdvancedTab.addEventListener('click', () => {
                this.toggleAdvancedTab();
            });
        }

        // Canvas panning and zooming
        if (this.canvas) {
            this.canvas.addEventListener('mousedown', (e) => this.handleCanvasMouseDown(e));
            this.canvas.addEventListener('mousemove', (e) => this.handleCanvasMouseMove(e));
            this.canvas.addEventListener('mouseup', (e) => this.handleCanvasMouseUp(e));
            this.canvas.addEventListener('wheel', (e) => this.handleCanvasWheel(e));

            // Touch and gesture events for mobile/touchpad support
            this.canvas.addEventListener('touchstart', (e) => this.handleTouchStart(e), { passive: false });
            this.canvas.addEventListener('touchmove', (e) => this.handleTouchMove(e), { passive: false });
            this.canvas.addEventListener('touchend', (e) => this.handleTouchEnd(e), { passive: false });

            // Gesture events for Safari/WebKit
            this.canvas.addEventListener('gesturestart', (e) => this.handleGestureStart(e), { passive: false });
            this.canvas.addEventListener('gesturechange', (e) => this.handleGestureChange(e), { passive: false });
            this.canvas.addEventListener('gestureend', (e) => this.handleGestureEnd(e), { passive: false });

            // Canvas click to deselect nodes and hide action buttons
            this.canvas.addEventListener('click', (e) => {
                if (e.target === this.canvas) {
                    this.deselectNode();
                    this.hideAllActionButtons();
                }
            });

            // Prevent context menu
            this.canvas.addEventListener('contextmenu', (e) => e.preventDefault());
        }

        // Edge Edit drawer buttons
        document.getElementById('closeEdgeEditor')?.addEventListener('click', () => this.cancelEdgeEditor());
        document.getElementById('cancelEdgeEdit')?.addEventListener('click', () => this.cancelEdgeEditor());
        document.getElementById('saveEdgeEdit')?.addEventListener('click', () => this.saveEdgeEditor());

        // Tabs
        document.getElementById('pathwayLabelTab')?.addEventListener('click', () => this.switchEdgeEditorTab('pathway'));
        document.getElementById('advancedSettingsTab')?.addEventListener('click', () => this.switchEdgeEditorTab('advanced'));

        // Add Condition button
        document.getElementById('addConditionBtn')?.addEventListener('click', () => this.addCondition());

        // Global keyboard listeners for Shift key
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Shift') {
                this.isShiftPressed = true;
                this.canvas.style.cursor = 'grab';
            }
        });

        document.addEventListener('keyup', (e) => {
            if (e.key === 'Shift') {
                this.isShiftPressed = false;
                this.canvas.style.cursor = 'default';
            }
        });

        console.log('Event listeners initialized successfully');
    }

    initializePathwayId() {
        // Extract pathway ID from URL parameters (check both 'id' and 'pathway_id')
        const urlParams = new URLSearchParams(window.location.search);
        this.pathwayId = urlParams.get('id') || urlParams.get('pathway_id') || null;
        
        // Also check for flowchart ID from template/global variables
        if (!this.pathwayId && window.flowchartId) {
            this.pathwayId = window.flowchartId;
        }
        
        console.log('Pathway ID initialized:', this.pathwayId);
    }

    initializeAIGeneratorButton() {
        const aiGeneratorBtn = document.getElementById('aiGeneratorBtn');
        if (aiGeneratorBtn) {
            aiGeneratorBtn.addEventListener('click', () => {
                this.openAIGenerator();
            });
            console.log('AI Generator button initialized');
        }
    }

    openAIGenerator() {
        console.log('Opening AI Generator...');
        window.location.href = '/ai-generator';
    }

    initializeTestPathwayButton() {
        const testPathwayBtn = document.getElementById('testPathwayBtn');
        if (testPathwayBtn) {
            testPathwayBtn.addEventListener('click', () => {
                this.openTestPathway();
            });
            console.log('Test Pathway button initialized');
        }
    }

    openTestPathway() {
        if (!this.pathwayId) {
            this.showNotification('Please save your flowchart first before testing', 'warning');
            return;
        }
        console.log('Opening Test Pathway with ID:', this.pathwayId);
        window.location.href = `/flowcharts/test-pathway?pathway_id=${this.pathwayId}`;
    }

    initializeSaveButton() {
        const saveBtn = document.getElementById('saveFlowchart');
        if (saveBtn) {
            saveBtn.addEventListener('click', () => {
                this.saveFlowchart();
            });
            console.log('Save button initialized');
        }
    }

    initializeClearButton() {
        const clearBtn = document.getElementById('clearFlowchartBtn');
        if (clearBtn) {
            // Remove any existing listeners
            clearBtn.replaceWith(clearBtn.cloneNode(true));
            const newClearBtn = document.getElementById('clearFlowchartBtn');

            newClearBtn.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                console.log('Clear Flowchart button clicked');

                if (confirm('Are you sure you want to clear the entire flowchart? This action cannot be undone.')) {
                    this.clearFlowchart();
                }
            });

            console.log('✅ Clear Flowchart button initialized');
        } else {
            console.warn('❌ Clear Flowchart button not found');
        }
    }

    initializeTopBarButtons() {
        console.log('Initializing all top bar buttons...');

        // Auto Layout button
        const autoLayoutBtn = document.getElementById('autoLayoutBtn');
        if (autoLayoutBtn) {
            autoLayoutBtn.replaceWith(autoLayoutBtn.cloneNode(true));
            const newAutoLayoutBtn = document.getElementById('autoLayoutBtn');
            newAutoLayoutBtn.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                console.log('Auto Layout button clicked');
                this.applyAutoLayout();
            });
            console.log('✅ Auto Layout button initialized');
        }

        // View JSON button
        const viewJsonBtn = document.getElementById('viewJsonBtn');
        if (viewJsonBtn) {
            viewJsonBtn.replaceWith(viewJsonBtn.cloneNode(true));
            const newViewJsonBtn = document.getElementById('viewJsonBtn');
            newViewJsonBtn.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                console.log('View JSON button clicked');
                this.showJsonPreview();
            });
            console.log('✅ View JSON button initialized');
        }

        // Update Pathway button
        const updatePathwayBtn = document.getElementById('updatePathwayBtn');
        if (updatePathwayBtn) {
            updatePathwayBtn.replaceWith(updatePathwayBtn.cloneNode(true));
            const newUpdatePathwayBtn = document.getElementById('updatePathwayBtn');
            newUpdatePathwayBtn.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                console.log('Update Pathway button clicked');
                this.updatePathway();
            });
            console.log('✅ Update Pathway button initialized');
        }

        console.log('Top bar buttons initialization complete');
    }

    initializeWABAChangeDetection() {
        // Store initial WABA ID for comparison
        this.currentWabaId = window.waba_id || null;
        
        // Listen for WABA dropdown changes (if it exists in header)
        const wabaDropdown = document.querySelector('select[onchange*="set-waba"]');
        if (wabaDropdown) {
            console.log('Found WABA dropdown, adding change listener');
            wabaDropdown.addEventListener('change', (e) => {
                const newWabaId = e.target.value;
                if (newWabaId !== this.currentWabaId) {
                    console.log(`WABA changing from ${this.currentWabaId} to ${newWabaId}`);
                    
                    // Show loading indicator
                    this.showNotification('Switching WhatsApp account...', 'info');
                    
                    // The browser will redirect automatically via the set-waba route
                    // Our backend will handle finding the appropriate flowchart
                }
            });
        }
        
        // Also listen for any WABA-related links being clicked
        document.addEventListener('click', (e) => {
            if (e.target.href && e.target.href.includes('/set-waba/')) {
                console.log('WABA change link clicked:', e.target.href);
                this.showNotification('Switching WhatsApp account...', 'info');
            }
        });
    }

    initializeUnsavedChangesWarning() {
        window.addEventListener('beforeunload', (e) => {
            if (this.hasUnsavedChanges) {
                e.preventDefault();
                e.returnValue = '';
            }
        });
    }

    autoCenterOnLoad() {
        setTimeout(() => {
            this.centerView();
        }, 500);
    }

    async loadSavedFlowchartFromDatabase() {
        try {
            console.log('Attempting to load flowchart from database...');

            // Always wait for DOM and canvas to be ready first
            await this.waitForCanvasReady();

            // If we have a pathway ID, prioritize loading from database API
            if (this.pathwayId) {
                console.log('Loading specific flowchart by ID:', this.pathwayId);
                try {
                    const response = await fetch(`/flowcharts/api/flowchart/${this.pathwayId}`);
                    if (response.ok) {
                        const data = await response.json();
                        console.log('API response data:', data);

                        let flowchartData = null;

                        // Handle flowchart_templates table structure
                        if (data.success && data.flowchart) {
                            const flowchart = data.flowchart;

                            // CRITICAL FIX: Store the original flowchart ID from database
                            this.pathwayId = flowchart.id;
                            console.log('✅ Stored original flowchart ID for future saves:', this.pathwayId);

                            // Extract flowchart_json from the database record
                            if (flowchart.flowchart_json) {
                                try {
                                    if (typeof flowchart.flowchart_json === 'string') {
                                        flowchartData = JSON.parse(flowchart.flowchart_json);
                                    } else {
                                        flowchartData = flowchart.flowchart_json;
                                    }
                                    console.log('✅ Successfully parsed flowchart_json from database');
                                } catch (parseError) {
                                    console.error('❌ Failed to parse flowchart_json:', parseError);
                                    return false;
                                }
                            } else {
                                console.warn('❌ No flowchart_json field in database record');
                                return false;
                            }
                        } else {
                            console.warn('❌ Invalid response format from API');
                            return false;
                        }

                        // Validate flowchart data structure
                        if (flowchartData && flowchartData.nodes && Array.isArray(flowchartData.nodes)) {
                            console.log('✅ Valid flowchart data loaded from database:', {
                                nodes: flowchartData.nodes.length,
                                edges: flowchartData.edges ? flowchartData.edges.length : 0
                            });

                            // Clear existing flowchart and render the loaded one
                            this.clearCanvas();
                            
                            try {
                                this.renderFlowchartFromJSON(flowchartData);
                                
                                // Mark as loaded and saved since it came from database
                                window.aiGeneratedFlowchartLoaded = true;
                                this.markAsSaved();

                                // Remove any error notifications
                                this.removeErrorNotifications();

                                // Center view after rendering is complete
                                setTimeout(() => {
                                    this.centerView();
                                }, 300);

                                return true;
                            } catch (renderError) {
                                console.error('❌ Failed to render flowchart:', renderError);
                                return false;
                            }
                        } else {
                            console.warn('❌ Invalid flowchart structure - missing nodes array');
                            return false;
                        }
                    } else if (response.status === 404) {
                        console.warn('❌ Flowchart not found in database (404)');
                        try {
                            const errorData = await response.json();
                            if (errorData.message) {
                                this.showNotification(errorData.message, 'error');
                            }
                        } catch (e) {
                            this.showNotification('Flowchart data not found', 'error');
                        }
                        return false;
                    } else if (response.status === 403) {
                        console.error('❌ Access denied to flowchart (403)');
                        this.showNotification('Access denied to this flowchart', 'error');
                        return false;
                    } else if (response.status === 400) {
                        console.error('❌ Invalid flowchart data (400)');
                        try {
                            const errorData = await response.json();
                            if (errorData.message) {
                                this.showNotification(errorData.message, 'error');
                            }
                        } catch (e) {
                            this.showNotification('Flowchart data is corrupted', 'error');
                        }
                        return false;
                    } else {
                        console.error('❌ Failed to fetch flowchart:', response.status, response.statusText);
                        this.showNotification('Failed to load flowchart', 'error');
                        return false;
                    }
                } catch (error) {
                    console.error('❌ Network error loading flowchart:', error);
                    return false;
                }
            }

            // No fallback needed - API-based loading is the only source
            console.log('📝 No flowchart data found via API');
            return false;
        } catch (error) {
            console.error('❌ Error in loadSavedFlowchartFromDatabase:', error);
            return false;
        }
    }

    removeErrorNotifications() {
        // Remove any existing error banners or notifications
        const errorBanners = document.querySelectorAll('[class*="bg-red"], [class*="error"]');
        errorBanners.forEach(banner => {
            if (banner.textContent && (
                banner.textContent.includes('Flowchart data not found') ||
                banner.textContent.includes('Failed to load') ||
                banner.textContent.includes('Invalid flowchart')
            )) {
                banner.remove();
            }
        });

        // Also remove any toast notifications that might be stuck
        const toasts = document.querySelectorAll('[class*="fixed"][class*="top-4"][class*="right-4"]');
        toasts.forEach(toast => {
            if (toast.textContent && (
                toast.textContent.includes('Flowchart data not found') ||
                toast.textContent.includes('Failed to load') ||
                toast.textContent.includes('Invalid flowchart')
            )) {
                toast.remove();
            }
        });
    }

    waitForCanvasReady() {
        return new Promise((resolve) => {
            let attempts = 0;
            const maxAttempts = 50; // 5 seconds max wait time

            const checkCanvas = () => {
                attempts++;

                // Check if DOM is ready
                if (document.readyState !== 'complete') {
                    console.log(`Canvas check ${attempts}: DOM not ready (${document.readyState})`);
                    if (attempts < maxAttempts) {
                        setTimeout(checkCanvas, 100);
                        return;
                    }
                }

                // Check if canvas elements exist
                if (!this.canvas || !this.svg) {
                    console.log(`Canvas check ${attempts}: Canvas elements not found`);
                    if (attempts < maxAttempts) {
                        setTimeout(checkCanvas, 100);
                        return;
                    }
                }

                // Check if canvas has proper dimensions
                const canvasRect = this.canvas.getBoundingClientRect();
                if (canvasRect.width === 0 || canvasRect.height === 0) {
                    console.log(`Canvas check ${attempts}: Canvas has no dimensions (${canvasRect.width}x${canvasRect.height})`);
                    if (attempts < maxAttempts) {
                        setTimeout(checkCanvas, 100);
                        return;
                    }
                }

                // Check if canvas container is visible
                const canvasContainer = document.getElementById('canvasContainer');
                if (!canvasContainer) {
                    console.log(`Canvas check ${attempts}: Canvas container not found`);
                    if (attempts < maxAttempts) {
                        setTimeout(checkCanvas, 100);
                        return;
                    }
                }

                const containerRect = canvasContainer.getBoundingClientRect();
                if (containerRect.width === 0 || containerRect.height === 0) {
                    console.log(`Canvas check ${attempts}: Canvas container has no dimensions (${containerRect.width}x${containerRect.height})`);
                    if (attempts < maxAttempts) {
                        setTimeout(checkCanvas, 100);
                        return;
                    }
                }

                // Check if SVG is properly initialized
                if (!this.svg.querySelector('#arrowhead')) {
                    console.log(`Canvas check ${attempts}: SVG arrow markers not initialized`);
                    this.createArrowMarker(); // Ensure arrow markers are created
                }

                // Additional check: ensure canvas is actually rendered and interactive
                const computedStyle = window.getComputedStyle(this.canvas);
                if (computedStyle.display === 'none' || computedStyle.visibility === 'hidden') {
                    console.log(`Canvas check ${attempts}: Canvas is hidden`);
                    if (attempts < maxAttempts) {
                        setTimeout(checkCanvas, 100);
                        return;
                    }
                }

                console.log(`✅ Canvas is ready for rendering after ${attempts} attempts`);
                console.log(`Canvas dimensions: ${canvasRect.width}x${canvasRect.height}`);
                console.log(`Container dimensions: ${containerRect.width}x${containerRect.height}`);
                resolve();
            };

            // Start checking immediately
            checkCanvas();
        });
    }

    checkAndLoadFromLocalStorage() {
        // For now, return false to use database approach
        return false;
    }

    convertAllEdges() {
        // Convert any old edge format to new format if needed
        this.edges.forEach(edge => {
            if (!edge.data) {
                edge.data = {
                    label: edge.label || 'Default Pathway',
                    description: '',
                    alwaysPick: false,
                    isHighlighted: false,
                    condition: []
                };
            }
        });
    }

    updateCounters() {
        const nodeCountElement = document.getElementById('nodeCount');
        const edgeCountElement = document.getElementById('edgeCount');

        if (nodeCountElement) {
            nodeCountElement.textContent = this.nodes.length;
        }
        if (edgeCountElement) {
            edgeCountElement.textContent = this.edges.length;
        }
    }

    updateSaveButtonState() {
        const saveBtn = document.getElementById('saveFlowchart');
        if (saveBtn) {
            if (this.hasUnsavedChanges) {
                saveBtn.textContent = 'Save Changes';
                saveBtn.className = 'bg-orange-600 hover:bg-orange-700 text-white px-3 py-2 rounded text-sm transition-colors';
            } else {
                saveBtn.textContent = 'Save Flowchart';
                saveBtn.className = 'bg-green-600 hover:bg-green-700 text-white px-3 py-2 rounded text-sm transition-colors';
            }
        }
    }

    markAsUnsaved() {
        this.hasUnsavedChanges = true;
        this.updateSaveButtonState();
    }

    markAsSaved() {
        this.hasUnsavedChanges = false;
        this.updateSaveButtonState();
    }

    clearCanvas() {
        // Clear existing nodes
        const existingNodes = this.canvas.querySelectorAll('.flowchart-node');
        existingNodes.forEach(node => node.remove());

        // Clear existing edges
        const existingEdges = this.svg.querySelectorAll('path, g');
        existingEdges.forEach(edge => edge.remove());

        // Clear floating toolbar
        this.hideFloatingToolbar();
    }

    renderFlowchartFromJSON(flowchartData) {
        try {
            console.log('renderFlowchartFromJSON called with:', flowchartData);

            if (!flowchartData) {
                console.error('No flowchart data provided');
                return false;
            }

            if (!flowchartData.nodes || !Array.isArray(flowchartData.nodes)) {
                console.error('Invalid or missing nodes array in flowchart data');
                return false;
            }

            // Validate each node has required properties
            const validNodes = flowchartData.nodes.filter(node => {
                if (!node || !node.id) {
                    console.warn('Skipping invalid node (missing id):', node);
                    return false;
                }

                // Ensure node has required data structure
                if (!node.data) {
                    node.data = {};
                }
                if (!node.position) {
                    node.position = { x: 200, y: 200 };
                }
                if (!node.data.name) {
                    node.data.name = 'Untitled Node';
                }
                if (!node.data.prompt) {
                    node.data.prompt = 'Default prompt';
                }

                return true;
            });

            if (validNodes.length === 0) {
                console.error('No valid nodes found in flowchart data');
                return false;
            }

            console.log(`Processing ${validNodes.length} valid nodes out of ${flowchartData.nodes.length} total`);

            // Clear existing flowchart
            this.clearCanvas();

            // Set new data
            this.nodes = validNodes;
            this.edges = flowchartData.edges || [];

            // Validate edges and ensure they reference existing nodes
            const nodeIds = new Set(this.nodes.map(node => node.id));
            this.edges = this.edges.filter(edge => {
                if (!edge || !edge.source || !edge.target) {
                    console.warn('Skipping invalid edge (missing source/target):', edge);
                    return false;
                }

                if (!nodeIds.has(edge.source) || !nodeIds.has(edge.target)) {
                    console.warn('Skipping edge with invalid node references:', edge);
                    return false;
                }

                // Ensure edge has proper data structure
                if (!edge.data) {
                    edge.data = {
                        label: 'Default Pathway',
                        description: '',
                        alwaysPick: false,
                        isHighlighted: false,
                        condition: []
                    };
                }

                return true;
            });

            console.log(`Processing ${this.edges.length} valid edges`);

            // Update node counter
            let maxId = 0;
            this.nodes.forEach(node => {
                if (node.id) {
                    const numId = parseInt(node.id.replace(/[^0-9]/g, ''));
                    if (!isNaN(numId) && numId > maxId) {
                        maxId = numId;
                    }
                }
            });
            this.nodeIdCounter = maxId + 1;

            // Render all nodes first
            console.log('Rendering nodes...');
            this.renderAllNodes();

            // Render edges immediately to avoid timing issues
            console.log('Rendering edges...');
            this.renderAllEdges();
            this.updateCounters();

            // Mark as saved since it's loaded from database
            this.markAsSaved();

            console.log('✅ Flowchart rendered successfully from JSON');
            console.log(`Final state: ${this.nodes.length} nodes, ${this.edges.length} edges`);
            return true;
        } catch (error) {
            console.error('Error in renderFlowchartFromJSON:', error);
            this.showNotification('Failed to render flowchart', 'error');
            return false;
        }
    }

    // Edge creation methods
    startEdgeCreation(sourceNodeId, event) {
        console.log('Starting edge creation from node:', sourceNodeId);
        this.isCreatingEdge = true;
        this.edgeStart = { nodeId: sourceNodeId, x: event.clientX, y: event.clientY };
        this.canvas.style.cursor = 'crosshair';

        // Create temporary edge for visual feedback
        this.createTempEdge(event.clientX, event.clientY);
    }

    createTempEdge(x, y) {
        // Remove existing temp edge
        if (this.tempEdge) {
            this.tempEdge.remove();
        }

        // Get source node output port position using actual DOM position
        const sourceOutputPort = document.querySelector(`[data-node-id="${this.edgeStart.nodeId}"] .output-port`);
        if (!sourceOutputPort) return;

        const outputRect = sourceOutputPort.getBoundingClientRect();
        const canvasRect = this.canvas.getBoundingClientRect();

        // Calculate exact positions as specified in requirements
        const sourceX = outputRect.left + outputRect.width/2 - canvasRect.left;
        const sourceY = outputRect.top + outputRect.height/2 - canvasRect.top;
        const targetX = x - canvasRect.left;
        const targetY = y - canvasRect.top;

        // Create temporary dashed line with exact stroke-dasharray as specified
        const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
        line.setAttribute('x1', sourceX);
        line.setAttribute('y1', sourceY);
        line.setAttribute('x2', targetX);
        line.setAttribute('y2', targetY);
        line.setAttribute('stroke', '#9ca3af');
        line.setAttribute('stroke-width', '2');
        line.setAttribute('stroke-dasharray', '5,5');
        line.classList.add('temp-edge');

        this.svg.appendChild(line);
        this.tempEdge = line;
    }

    updateTempEdge(x, y) {
        if (this.tempEdge) {
            const canvasRect = this.canvas.getBoundingClientRect();
            // Update temp edge to follow mouse/touch cursor
            const targetX = x - canvasRect.left;
            const targetY = y - canvasRect.top;

            this.tempEdge.setAttribute('x2', targetX);
            this.tempEdge.setAttribute('y2', targetY);
        }
    }

    finishEdgeCreation(targetNodeId) {
        if (!this.isCreatingEdge || !this.edgeStart) return;

        const sourceNodeId = this.edgeStart.nodeId;
        if (sourceNodeId === targetNodeId) {
            console.log('Cannot create edge to same node');
            this.cancelEdgeCreation();
            return;
        }

        // Check if edge already exists
        const existingEdge = this.edges.find(e =>
            e.source === sourceNodeId && e.target === targetNodeId
        );

        if (existingEdge) {
            console.log('Edge already exists');
            this.cancelEdgeCreation();
            return;
        }

        // Create new edge with exact structure specified in requirements
        const edge = {
            id: `reactflow__edge-${sourceNodeId}-${targetNodeId}`,
            type: "custom",
            source: sourceNodeId,
            target: targetNodeId,
            data: {
                label: "Default Pathway",
                description: "",
                alwaysPick: false,
                isHighlighted: false,
                condition: []
            }
        };

        this.edges.push(edge);
        this.renderAllEdges();
        this.updateCounters();

        console.log('Edge created:', edge);

        this.cancelEdgeCreation();
    }

    cancelEdgeCreation() {
        this.isCreatingEdge = false;
        this.edgeStart = null;
        this.canvas.style.cursor = 'default';

        if (this.tempEdge) {
            this.tempEdge.remove();
            this.tempEdge = null;
        }
    }


    async createInitialNodes() {
        console.log('createInitialNodes triggered - using EXACT Standard JSON structure');

        // Check and load from localStorage with defensive checks
        if (this.checkAndLoadFromLocalStorage()) {
            return; // Exit early if flowchart was loaded from localStorage
        }

        // Check if AI flowchart was loaded, if so skip default nodes
        if (window.aiGeneratedFlowchartLoaded) {
            console.log('⚠️ AI flowchart already loaded, skipping default nodes');
            return;
        }

        // Check if nodes already exist (from database load)
        if (this.nodes && this.nodes.length > 0) {
            console.log('⚠️ Nodes already exist, skipping default nodes creation');
            return;
        }

        // Don't create demo nodes if pathway ID exists (should load from database)
        if (this.pathwayId) {
            console.log('⚠️ Pathway ID exists, skipping default nodes - should load from database');
            return;
        }

        // Wait for canvas to be ready
        await this.waitForCanvasReady();

        // Clear any existing nodes first
        this.nodes = [];
        this.edges = [];

        // Calculate center position for canvas center visibility
        const canvasContainer = document.getElementById('canvasContainer');
        const canvasWidth = canvasContainer.clientWidth || window.innerWidth - 256; // Subtract sidebar width
        const canvasHeight = canvasContainer.clientHeight || window.innerHeight - 80; // Subtract header height
        const centerX = Math.max(150, (canvasWidth / 2) - 120); // Center of canvas minus half node width
        const centerY = Math.max(100, 150); // Start from reasonable top position

        console.log('Canvas dimensions:', { width: canvasWidth, height: canvasHeight });
        console.log('Calculated center position:', { x: centerX, y: centerY });

        // Create Initial Introduction node - EXACT Standard JSON structure
        const introNode = {
            id: this.generateUUID(),
            type: "Default",
            position: { x: centerX, y: centerY },
            data: {
                name: "Welcome Message",
                prompt: "# Background\nSomeone has just messaged us on WhatsApp. This initial message sets the tone for the entire conversation, so it's crucial to be warm, friendly, and helpful. The goal is to make them feel welcomed and guide them toward getting the help they need.\n\n# Goal\nSend a warm welcome message and ask how you can help them today. Build rapport and establish trust from the first interaction.\n\n# Tone\nUse a warm, conversational, and professional tone. Be genuine and approachable while maintaining professionalism. Avoid overly formal language.\n\n# Example\n\"Hi there! 👋 Thanks for reaching out to us on WhatsApp. I'm here to help you with any questions you might have about our services. How can I assist you today?\"",
                extractVars: [],
                modelOptions: {
                    newTemperature: 0.7
                },
                // All Standard JSON toggles at root level
                skipUserResponse: false,
                disableRepeat: false,
                blockInterruptions: false,
                dynamicInterruption: true,
                conditionOverride: false,
                globalNode: false,
                loopCondition: false,
                pathwayExamples: [],
                dialogueExamples: [],
                conditionExamples: []
            },
            style: { backgroundColor: 'rgb(34, 197, 94)', color: 'white' }
        };

        // Create Default Node - EXACT Standard JSON structure
        const defaultNode = {
            id: this.generateUUID(),
            type: "Default",
            position: { x: centerX, y: centerY + 140 },
            data: {
                name: "Information Collection",
                prompt: "# Background\nThe user has now responded to your welcome message via WhatsApp. This is where you gather information about their inquiry or needs. They may have specific questions or need guidance on our services.\n\n# Goal\nRead their message and ask relevant questions to understand their needs better. Collect key information that will help provide targeted assistance.\n\n# Tone\nBe attentive, helpful, and conversational. Show genuine interest in their needs while keeping the interaction natural and engaging.\n\n# Example\n\"Thanks for letting me know! I\'d love to help you with [their specific inquiry]. To give you the best assistance, could you tell me a bit more about [relevant follow-up question]? This will help me provide you with the most relevant information.\"",
                extractVars: [],
                modelOptions: {
                    newTemperature: 0.7
                },
                // All Standard JSON toggles at root level
                skipUserResponse: false,
                disableRepeat: false,
                blockInterruptions: false,
                dynamicInterruption: true,
                conditionOverride: false,
                globalNode: false,
                loopCondition: false,
                pathwayExamples: [],
                dialogueExamples: [],
                conditionExamples: []
            },
            style: { backgroundColor: 'rgb(59, 130, 246)', color: 'white' }
        };

        // Create End Chat node - EXACT Standard JSON structure
        const endChatNode = {
            id: this.generateUUID(),
            type: "Default",
            position: { x: centerX, y: centerY + 280 },
            data: {
                name: "Conversation Conclusion",
                prompt: "# Background\nThis is the end of the WhatsApp conversation. You want to leave the user with a positive impression and ensure they feel their question was addressed. This final interaction should reinforce the value provided.\n\n# Goal\nThank the user for messaging us, summarize what was discussed if appropriate, and end the conversation on a positive note while leaving the door open for future contact.\n\n# Tone\nBe warm, appreciative, and professional. Express genuine gratitude for their time and leave them feeling valued and satisfied with the interaction.\n\n# Example\n\"Perfect! I\'m glad I could help you with [summary of assistance provided]. Thanks so much for reaching out to us today! 😊 If you have any other questions in the future, don\'t hesitate to message us again. Have a wonderful day!\"",
                extractVars: [],
                modelOptions: {
                    newTemperature: 0.5
                },
                // All Standard JSON toggles at root level
                skipUserResponse: true,
                disableRepeat: false,
                blockInterruptions: true,
                dynamicInterruption: false,
                conditionOverride: false,
                globalNode: false,
                loopCondition: false,
                pathwayExamples: [],
                dialogueExamples: [],
                conditionExamples: []
            },
            style: { backgroundColor: 'rgb(239, 68, 68)', color: 'white' }
        };

        this.nodes = [introNode, defaultNode, endChatNode];
        console.log('Initial nodes created with Standard JSON structure:', this.nodes.length);

        // Create edges with EXACT Standard JSON structure
        const edge1 = {
            id: `reactflow__edge-${introNode.id}-${defaultNode.id}`,
            type: "custom",
            source: introNode.id,
            target: defaultNode.id,
            data: {
                label: "User Responds",
                description: "When the user responds to the welcome message with their inquiry",
                alwaysPick: false,
                isHighlighted: false,
                condition: []
            }
        };

        const edge2 = {
            id: `reactflow__edge-${defaultNode.id}-${endChatNode.id}`,
            type: "custom",
            source: defaultNode.id,
            target: endChatNode.id,
            data: {
                label: "Information Gathered",
                description: "When the user's information has been collected and help provided",
                alwaysPick: false,
                isHighlighted: false,
                condition: []
            }
        };

        this.edges = [edge1, edge2];
        console.log('Initial edges created with Standard JSON structure:', this.edges.length);

        // Render all nodes
        this.nodes.forEach(node => this.renderNode(node));

        // Render edges after a short delay to ensure nodes are positioned
        setTimeout(() => {
            this.renderAllEdges();
        }, 100);

        this.updateCounters();
        this.updateSaveButtonState();

        console.log('✅ Standard JSON flowchart creation complete');
    }

    addNode(type, x = 300, y = 200) {
        const nodeConfig = this.getNodeConfig(type);

        // Generate Standard JSON structure node
        const node = {
            id: this.generateUUID(),
            type: "Default",
            position: { x, y },
            data: {
                name: type === 'greeting' ? "Initial Introduction" : "New Node",
                prompt: nodeConfig.defaultPrompt || "# Background\nDescribe the context for this conversation step. What has happened previously and what is the current situation?\n\n# Goal\nDefine the specific objective for this node. What should be accomplished in this step?\n\n# Tone\nDescribe the communication style and tone that should be used in this interaction.\n\n# Example\nProvide a concrete example of how this interaction should flow or what the response might look like.",
                extractVars: [],
                modelOptions: {
                    newTemperature: 0.7
                },
                // All Standard JSON toggles at root level
                skipUserResponse: false,
                disableRepeat: false,
                blockInterruptions: false,
                dynamicInterruption: true,
                conditionOverride: false,
                globalNode: false,
                loopCondition: false,
                pathwayExamples: [],
                dialogueExamples: [],
                conditionExamples: []
            },
            style: nodeConfig.style || { backgroundColor: 'rgb(107, 114, 128)', color: 'white' }
        };

        this.nodes.push(node);
        this.renderNode(node);
        this.updateCounters();
        this.markAsUnsaved();

        console.log('✅ New node created with Standard JSON structure:', node);
        return node;
    }

    generateUUID() {
        return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
            const r = Math.random() * 16 | 0;
            const v = c == 'x' ? r : (r & 0x3 | 0x8);
            return v.toString(16);
        });
    }

    getNodeConfig(type) {
        const configs = {
            greeting: {
                name: 'Greeting',
                icon: 'fas fa-hand-wave',
                defaultPrompt: '# Background\nThis is the initial contact with the user via WhatsApp. They may be unfamiliar with our service and need to be welcomed warmly.\n\n# Goal\nProvide a warm welcome and establish the purpose of the interaction while making the user feel comfortable.\n\n# Tone\nFriendly, welcoming, and professional. Use conversational language appropriate for WhatsApp messaging.\n\n# Example\n"Hello! 👋 Welcome to our WhatsApp service. Thanks for reaching out - I\'m here to help you with any questions you might have. How can I assist you today?"',
                style: { backgroundColor: 'rgb(34, 197, 94)', color: 'white' }
            },
            question: {
                name: 'Question',
                icon: 'fas fa-question',
                defaultPrompt: '# Background\nAt this stage, we need to gather specific information from the user to better understand their needs and provide targeted assistance.\n\n# Goal\nAsk relevant questions to collect the information needed to help the user effectively.\n\n# Tone\nCurious but not intrusive, helpful, and conversational. Make the user feel that the questions serve their benefit.\n\n# Example\n"To help you better, I\'d like to understand a bit more about your situation. Could you tell me [specific question relevant to context]?"',
                style: { backgroundColor: 'rgb(59, 130, 246)', color: 'white' }
            },
            response: {
                name: 'Response',
                icon: 'fas fa-reply',
                defaultPrompt: '# Background\nThe user has provided information or asked a question, and now we need to provide a helpful, informative response that addresses their needs.\n\n# Goal\nDeliver accurate, relevant information that directly addresses the user\'s inquiry or needs.\n\n# Tone\nHelpful, informative, and clear. Ensure the information is easy to understand and actionable.\n\n# Example\n"Thanks for that information! Based on what you\'ve told me, here\'s what I can help you with: [relevant information/solution]. This should help you [specific benefit]."',
                style: { backgroundColor: 'rgb(234, 179, 8)', color: 'white' }
            },
            'customer-response': {
                name: 'Customer Response',
                icon: 'fas fa-user',
                defaultPrompt: '# Background\nWe are waiting for the user to provide their input, response, or decision based on the previous interaction.\n\n# Goal\nEncourage the user to respond and provide any additional guidance if needed for their response.\n\n# Tone\nPatient, encouraging, and supportive. Make it clear what kind of response is expected.\n\n# Example\n"Please take your time to think about it. When you\'re ready, just let me know [what specific response is needed]. I\'m here whenever you\'re ready to continue."',
                style: { backgroundColor: 'rgb(234, 179, 8)', color: 'white' }
            },
            transfer: {
                name: 'Transfer Call',
                icon: 'fas fa-phone',
                defaultPrompt: '# Background\nThe user\'s inquiry requires specialized assistance that goes beyond the current chat capabilities, necessitating transfer to a human agent or specialist.\n\n# Goal\nExplain the transfer process, set expectations, and ensure a smooth handoff to the appropriate department or specialist.\n\n# Tone\nReassuring, professional, and helpful. Make the user feel that the transfer is for their benefit.\n\n# Example\n"I want to make sure you get the best help possible for this. Let me connect you with one of our specialists who can assist you further. They\'ll be with you shortly - please hold on!"',
                style: { backgroundColor: 'rgb(249, 115, 22)', color: 'white' }
            },
            'end-call': {
                name: 'End Call',
                icon: 'fas fa-stop',
                defaultPrompt: '# Background\nThe conversation has reached its natural conclusion. All questions have been addressed and the user\'s needs have been met.\n\n# Goal\nEnd the conversation on a positive note, ensure satisfaction, and leave the door open for future contact.\n\n# Tone\nAppreciative, warm, and professional. Express gratitude and reinforce the positive relationship.\n\n# Example\n"It was great helping you today! 😊 I hope I was able to answer all your questions. If you need anything else in the future, don\'t hesitate to reach out. Have a wonderful day!"',
                style: { backgroundColor: 'rgb(239, 68, 68)', color: 'white' }
            }
        };

        return configs[type] || configs.greeting;
    }

    renderNode(node) {
        console.log('renderNode called for:', node.id, 'at position:', node.position);

        // Ensure node has required properties with safe fallbacks
        if (!node.data) {
            node.data = {};
        }
        if (!node.data.name) {
            node.data.name = node.label || node.text || 'Untitled Node';
        }
        if (!node.data.prompt) {
            node.data.prompt = 'Default prompt';
        }
        if (!node.data.nodeType) {
            node.data.nodeType = 'default';
        }
        if (!node.position) {
            node.position = { x: 150, y: 100 };
        }
        if (!node.style) {
            node.style = {};
        }


        // Set safe default colors based on node type
        const getDefaultStyle = (nodeType) => {
            const defaultStyles = {
                'greeting': { backgroundColor: 'rgb(34, 197, 94)', color: 'white' },
                'question': { backgroundColor: 'rgb(59, 130, 246)', color: 'white' },
                'response': { backgroundColor: 'rgb(234, 179, 8)', color: 'white' },
                'end': { backgroundColor: 'rgb(239, 68, 68)', color: 'white' },
                'default': { backgroundColor: 'rgb(107, 114, 128)', color: 'white' }
            };
            return defaultStyles[nodeType] || defaultStyles.default;
        };

        const defaultStyle = getDefaultStyle(node.data.nodeType);
        const backgroundColor = node.style.backgroundColor || defaultStyle.backgroundColor;
        const textColor = node.style.color || defaultStyle.color;

        // Create node element with group class for hover effects
        const nodeElement = document.createElement('div');
        const isSelected = node.id === this.selectedNodeId;
        nodeElement.className = `flowchart-node group absolute border-2 ${isSelected ? 'border-blue-500 bg-blue-50' : 'border-gray-600'} rounded-lg p-3 min-w-48 max-w-64 shadow-lg hover:shadow-xl transition-all duration-200 cursor-move select-none`;
        nodeElement.id = `node-${node.id}`;
        nodeElement.style.left = `${node.position.x}px`;
        nodeElement.style.top = `${node.position.y}px`;
        nodeElement.style.backgroundColor = backgroundColor;
        nodeElement.style.color = textColor;
        nodeElement.dataset.nodeId = node.id;

        // Add Start and Default labels if this is the start node
        const startLabel = node.data.isStart ? '<span class="absolute -top-2 -left-2 text-xs font-semibold uppercase text-green-500 bg-gray-900 px-1 rounded">Start</span>' : '';
        const defaultLabel = '<span class="absolute -top-2 -right-2 text-xs font-medium bg-gray-100 text-gray-800 px-1 rounded">Default</span>';

        // Tag rendering
        const tagHTML = node.data.tagName
            ? `<div class="flex items-center text-xs mt-2">
                <div style="background-color: ${node.data.tagColor || '#000000'};" class="w-2 h-2 rounded-full mr-2"></div>
                <span>${node.data.tagName}</span>
            </div>`
            : '';

        // Clean node design with top-to-bottom ports and action buttons
        nodeElement.innerHTML = `
            ${startLabel}
            ${defaultLabel}

            <!-- Input Port (top center) -->
            <div class="input-port absolute w-3 h-3 bg-gray-400 border-2 border-white rounded-full cursor-pointer hover:bg-green-500 transition-colors z-30"
                 data-node-id="${node.id}"
                 style="top: -6px; left: 50%; transform: translateX(-50%);">
            </div>

            <!-- Output Port (bottom center) -->
            <div class="output-port absolute w-3 h-3 bg-gray-400 border-2 border-white rounded-full cursor-pointer hover:bg-blue-500 transition-colors z-30"
                 data-node-id="${node.id}"
                 style="bottom: -6px; left: 50%; transform: translateX(-50%);">
            </div>



            <div class="flex items-center justify-between mb-2">
                <div class="flex items-center space-x-2">
                    <i class="fas fa-play text-sm"></i>
                    <span class="font-semibold text-sm">${node.data.name}</span>
                </div>
                <button class="edit-node-btn w-6 h-6 bg-blue-600 hover:bg-blue-700 text-white rounded-full flex items-center justify-center transition-colors opacity-80 hover:opacity-100" title="Edit Node">
                    <i class="fas fa-edit text-xs"></i>
                </button>
            </div>
            <div class="text-xs opacity-90 leading-relaxed">
                ${(node.data.prompt || '').substring(0, 80)}${(node.data.prompt || '').length > 80 ? '...' : ''}
            </div>
            ${tagHTML}
        `;

        // Add click handler for node selection
        nodeElement.addEventListener('click', (e) => {
            e.stopPropagation();

            // Only select if not currently dragging
            if (!this.isDragging) {
                this.selectNode(node.id);
            }
        });

        // Add improved drag functionality
        this.addNodeDragListeners(nodeElement, node);

        // Add port event listeners
        const outputPort = nodeElement.querySelector('.output-port');
        const inputPort = nodeElement.querySelector('.input-port');

        if (outputPort) {
            outputPort.addEventListener('mousedown', (e) => {
                e.stopPropagation();
                this.startEdgeCreation(node.id, e);
            });
        }

        if (inputPort) {
            inputPort.addEventListener('mouseup', (e) => {
                e.stopPropagation();
                if (this.isCreatingEdge) {
                    this.finishEdgeCreation(node.id);
                }
            });
        }



        // Append to canvas
        this.canvas.appendChild(nodeElement);

        console.log('Node rendered:', node.id, 'Element appended to canvas');
    }



    addNodeDragListeners(element, node) {
        let isDragging = false;
        let dragStartX, dragStartY;
        let originalCursor = element.style.cursor;

        element.addEventListener('mousedown', (e) => {
            // Don't drag if clicking on ports
            if (e.target.classList.contains('output-port') || e.target.classList.contains('input-port')) {
                return;
            }

            // Select this node
            this.selectNode(node.id);

            isDragging = true;
            this.isDragging = true; // Set global dragging state
            const rect = this.canvas.getBoundingClientRect();
            dragStartX = e.clientX - rect.left - node.position.x;
            dragStartY = e.clientY - rect.top - node.position.y;

            element.style.zIndex = '1000';
            element.style.cursor = 'grabbing';
            e.preventDefault();
            e.stopPropagation();
        });

        document.addEventListener('mousemove', (e) => {
            if (isDragging) {
                const rect = this.canvas.getBoundingClientRect();
                const newX = e.clientX - rect.left - dragStartX;
                const newY = e.clientY - rect.top - dragStartY;

                // Keep node within reasonable bounds (allow some overflow for scrolling)
                const minX = -50; // Allow slight negative positioning
                const minY = -50; // Allow slight negative positioning
                const maxX = Math.max(rect.width, 1200) - 150; // Ensure minimum workspace
                const maxY = Math.max(rect.height, 800) - 100; // Ensure minimum workspace

                node.position.x = Math.max(minX, Math.min(maxX, newX));
                node.position.y = Math.max(minY, Math.min(maxY, newY));

                element.style.left = `${node.position.x}px`;
                element.style.top = `${node.position.y}px`;

                // Update floating toolbar position if this node is selected
                if (this.selectedNodeId === node.id) {
                    this.updateFloatingToolbarPosition(node.id);
                }

                this.renderAllEdges();
            }
        });

        document.addEventListener('mouseup', () => {
            if (isDragging) {
                isDragging = false;
                this.isDragging = false; // Reset global dragging state
                element.style.zIndex = '';
                element.style.cursor = 'move';
            }
        });

        // Add hover cursor
        element.addEventListener('mouseenter', () => {
            if (!isDragging) element.style.cursor = 'move';
        });

        element.addEventListener('mouseleave', () => {
            if (!isDragging) element.style.cursor = originalCursor;
        });
    }



    duplicateNode(nodeId) {
        console.log('Duplicating node:', nodeId);
        const originalNode = this.nodes.find(n => n.id === nodeId);
        if (!originalNode) return;

        // Clean up all menus and floating toolbars
        this.hideFloatingToolbar();
        this.hideAllActionButtons();

        // Create a copy with new ID and offset position
        const newNode = {
            ...originalNode,
            id: this.generateUUID(),
            position: {
                x: originalNode.position.x + 50,
                y: originalNode.position.y + 50
            }
        };

        // Add to nodes array
        this.nodes.push(newNode);

        // Re-render
        this.renderAllNodes();
        this.ensureNodeEventListeners();
        this.renderAllEdges();
        this.updateCounters();
        this.markAsUnsaved();

        this.showNotification('Node duplicated successfully!', 'success');
    }

    copyNodeToClipboard(nodeId) {
        console.log('Copying node to clipboard:', nodeId);
        const node = this.nodes.find(n => n.id === nodeId);
        if (!node) return;

        // Clean up all menus and floating toolbars
        this.hideFloatingToolbar();
        this.hideAllActionButtons();

        // Create a simplified copy for clipboard
        const clipboardData = {
            name: node.data.name,
            prompt: node.data.prompt,
            nodeType: node.data.nodeType,
            style: node.style
        };

        // Copy to clipboard
        navigator.clipboard.writeText(JSON.stringify(clipboardData, null, 2))
            .then(() => {
                this.showNotification('Node copied to clipboard!', 'success');
            })
            .catch(err => {
                console.error('Failed to copy to clipboard:', err);
                this.showNotification('Failed to copy to clipboard', 'error');
            });
    }

    selectNode(nodeId) {
        this.selectedNodeId = nodeId;
        this.showFloatingToolbar(nodeId);
    }

    deselectNode() {
        this.selectedNodeId = null;
        this.hideFloatingToolbar();
    }

    showFloatingToolbar(nodeId) {
        this.hideFloatingToolbar(); // Remove any existing toolbar

        const nodeElement = document.querySelector(`[data-node-id="${nodeId}"]`);
        if (!nodeElement) return;

        const toolbar = document.createElement('div');
        toolbar.id = 'floatingToolbar';
        toolbar.className = 'absolute z-50 bg-gray-800 border border-gray-600 rounded-lg p-2 space-y-2';

        // Position toolbar to the right of the node using node position data
        const node = this.nodes.find(n => n.id === nodeId);
        if (!node) return;

        const toolbarX = node.position.x + 250; // Node width + margin
        const toolbarY = node.position.y + 10; // Slight offset from top

        toolbar.style.left = `${toolbarX}px`;
        toolbar.style.top = `${toolbarY}px`;

        toolbar.innerHTML = `
            <button class="w-8 h-8 flex items-center justify-center bg-gray-700 hover:bg-gray-600 rounded transition-colors floating-toolbar-edit-btn" data-node-id="${nodeId}" title="Edit Node">
                <i class="fas fa-edit text-xs text-white"></i>
            </button>
            <button class="w-8 h-8 flex items-center justify-center bg-gray-700 hover:bg-red-600 rounded transition-colors floating-toolbar-delete-btn" data-node-id="${nodeId}" title="Delete Node">
                <i class="fas fa-trash text-xs text-white"></i>
            </button>
            <button class="w-8 h-8 flex items-center justify-center bg-gray-700 hover:bg-blue-600 rounded transition-colors floating-toolbar-duplicate-btn" data-node-id="${nodeId}" title="Duplicate Node">
                <i class="fas fa-copy text-xs text-white"></i>
            </button>
            <button class="w-8 h-8 flex items-center justify-center bg-gray-700 hover:bg-green-600 rounded transition-colors floating-toolbar-clipboard-btn" data-node-id="${nodeId}" title="Copy to Clipboard">
                <i class="fas fa-clipboard text-xs text-white"></i>
            </button>
        `;

        // Add event listeners properly instead of using onclick
        const editBtn = toolbar.querySelector('.floating-toolbar-edit-btn');
        const deleteBtn = toolbar.querySelector('.floating-toolbar-delete-btn');
        const duplicateBtn = toolbar.querySelector('.floating-toolbar-duplicate-btn');
        const clipboardBtn = toolbar.querySelector('.floating-toolbar-clipboard-btn');

        if (editBtn) {
            editBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                console.log('Floating toolbar edit clicked for node:', nodeId);
                this.editNode(nodeId);
            });
        }

        if (deleteBtn) {
            deleteBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                console.log('Floating toolbar delete clicked for node:', nodeId);
                this.deleteNode(nodeId);
            });
        }

        if (duplicateBtn) {
            duplicateBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                console.log('Floating toolbar duplicate clicked for node:', nodeId);
                this.duplicateNode(nodeId);
            });
        }

        if (clipboardBtn) {
            clipboardBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                console.log('Floating toolbar clipboard clicked for node:', nodeId);
                this.copyNodeToClipboard(nodeId);
            });
        }

        this.canvas.appendChild(toolbar);
    }

    hideFloatingToolbar() {
        const existingToolbar = document.getElementById('floatingToolbar');
        if (existingToolbar) {
            existingToolbar.remove();
        }
    }

    hideAllActionButtons() {
        // Hide floating toolbar
        this.hideFloatingToolbar();

        // Hide any other action buttons or menus that might be open
        const existingMenus = document.querySelectorAll('.context-menu, .action-menu, .node-menu');
        existingMenus.forEach(menu => menu.remove());

        // Hide any open drawers or modals
        const openDrawers = document.querySelectorAll('.drawer.translate-x-0');
        openDrawers.forEach(drawer => {
            drawer.classList.add('translate-x-full');
            drawer.classList.remove('translate-x-0');
        });

        // Hide any open modals
        const openModals = document.querySelectorAll('.modal:not(.hidden)');
        openModals.forEach(modal => {
            modal.classList.add('hidden');
        });
    }

    updateFloatingToolbarPosition(nodeId) {
        const toolbar = document.getElementById('floatingToolbar');
        const node = this.nodes.find(n => n.id === nodeId);

        if (!toolbar || !node) return;

        // Update toolbar position to follow the node using node position data
        const toolbarX = node.position.x + 250; // Node width + margin
        const toolbarY = node.position.y + 10; // Slight offset from top

        toolbar.style.left = `${toolbarX}px`;
        toolbar.style.top = `${toolbarY}px`;
    }

    saveNodeEdit() {
        if (!this.selectedNode) {
            console.warn('No node selected for editing');
            return;
        }

        const node = this.selectedNode;

        // Get form values with null checks
        const nodeTypeSelect = document.getElementById('nodeTypeSelect');
        const nodeTitleInput = document.getElementById('nodeTitleInput');
        const nodePromptInput = document.getElementById('nodePromptInput');
        const nodeTemperature = document.getElementById('nodeTemperature');
        const nodeTagName = document.getElementById('nodeTagName');
        const nodeTagColor = document.getElementById('nodeTagColor');

        // Initialize data objects if they don't exist
        if (!node.data) node.data = {};
        if (!node.data.modelOptions) node.data.modelOptions = {};

        // Update basic node data
        if (nodeTypeSelect) node.type = nodeTypeSelect.value || 'default';
        if (nodeTitleInput) node.data.name = nodeTitleInput.value || 'Untitled Node';
        if (nodePromptInput) node.data.prompt = nodePromptInput.value || '';

        // Only temperature goes into modelOptions
        if (nodeTemperature) node.data.modelOptions.newTemperature = parseFloat(nodeTemperature.value) || 0.2;

        // Handle tag inputs
        if (nodeTagName) node.data.tagName = nodeTagName.value || '';
        if (nodeTagColor) node.data.tagColor = nodeTagColor.value || '#000000';

        // Handle loop condition
        const loopConditionToggle = document.getElementById('loopConditionToggle');
        if (loopConditionToggle) {
            node.data.loopCondition = loopConditionToggle.checked;
            if (node.data.loopCondition && loopConditionInput) {
                node.data.loopConditionText = loopConditionInput.value || '';
            }
        }

        // Handle variable extraction data
        const extractVariablesToggle = document.getElementById('extractVariablesToggle');
        const extractionEnabled = extractVariablesToggle?.checked || false;

        if (extractionEnabled) {
            // Collect variables from the UI
            const variables = [];
            document.querySelectorAll('#variablesList .variable-item').forEach(item => {
                const fieldInput = item.querySelector('.variable-field-input');
                const typeSelect = item.querySelector('.variable-type-select');
                const descriptionInput = item.querySelector('.variable-description-input');

                if (fieldInput?.value.trim()) {
                    variables.push({
                        field: fieldInput.value.trim(),
                        type: typeSelect?.value || 'String',
                        description: descriptionInput?.value.trim() || '',
                        spellingPrecision: item.querySelector('.spelling-precision-toggle')?.checked || false
                    });
                }
            });

            node.data.extractVars = variables;

            // Save extraction settings
            node.data.extractSettings = {
                ignorePreviouslyExtracted: ignorePreviouslyExtracted?.checked || false,
                extractionPrompt: extractionPromptSelect?.value === 'custom' ?
                    customExtractionPrompt?.value.trim() : extractionPromptSelect?.value || ''
            };
        } else {
            // Clear extraction data if disabled
            delete node.data.extractVars;
            delete node.data.extractSettings;
        }

        // Update ALL toggle states at root level in node.data (NOT in modelOptions)
        const toggles = [
            { id: 'globalNodeToggle', prop: 'globalNode' },
            { id: 'extractVariablesToggle', prop: 'extractVars' }, // This should actually be handled by extractionEnabled block above
            { id: 'dynamicInterruptionToggle', prop: 'dynamicInterruption' },
            { id: 'skipUserResponseToggle', prop: 'skipUserResponse' },
            { id: 'blockInterruptionsToggle', prop: 'blockInterruptions' },
            { id: 'disableRepeatToggle', prop: 'disableRepeat' },
            { id: 'conditionOverrideToggle', prop: 'conditionOverride' }
        ];

        toggles.forEach(toggle => {
            const element = document.getElementById(toggle.id);
            if (element) {
                node.data[toggle.prop] = element.checked;
            }
        });

        // Update node visual style based on type
        const config = this.getNodeConfig(node.type);
        if (config) {
            node.style = {
                backgroundColor: config.backgroundColor || '#22c55e',
                color: config.color || 'white'
            };
        }

        console.log('Node data updated:', node.data);

        // Re-render the node
        this.renderAllNodes();
        this.renderAllEdges();

        // Hide modal
        this.hideNodeEditorDrawer();

        // Show success notification
        this.showNotification('Node saved successfully!', 'success');
        this.markAsUnsaved(); // Mark as unsaved when node is edited
    }

    addEdge(sourceId, targetId) {
        const edge = {
            id: `edge_${this.edgeIdCounter++}`,
            source: sourceId,
            target: targetId
        };

        this.edges.push(edge);
        this.updateCounters();
        this.markAsUnsaved(); // Mark as unsaved when edge is added
        return edge;
    }

    deleteNode(nodeId) {
        console.log('Deleting node:', nodeId);
        this.nodes = this.nodes.filter(node => node.id !== nodeId);
        this.edges = this.edges.filter(edge => edge.source !== nodeId && edge.target !== nodeId);
        this.selectedNodeId = null;
        this.hideFloatingToolbar();
        this.renderAllNodes();
        this.renderAllEdges();
        this.updateCounters();
        this.markAsUnsaved();
        this.showNotification('Node deleted successfully!', 'success');
    }


    clearFlowchart() {
        console.log('Clearing flowchart...');

        // Clear existing nodes and toolbar
        const existingNodes = this.canvas.querySelectorAll('.flowchart-node');
        existingNodes.forEach(node => node.remove());

        // Clear existing edges
        const existingEdges = this.svg.querySelectorAll('path, g');
        existingEdges.forEach(edge => edge.remove());

        this.nodes = [];
        this.edges = [];
        this.selectedNodeId = null;
        this.hideFloatingToolbar();

        this.updateCounters();
        this.markAsUnsaved();

        // Re-render an empty canvas
        this.renderAllNodes();
        this.renderAllEdges();

        console.log('Flowchart cleared successfully');
    }

    renderAllNodes() {
        console.log('Rendering all nodes. Total nodes:', this.nodes.length);

        // Clear existing nodes and toolbar
        const existingNodes = this.canvas.querySelectorAll('.flowchart-node');
        existingNodes.forEach(node => node.remove());
        this.hideFloatingToolbar();

        // Render all nodes with error handling
        let successfullyRendered = 0;
        this.nodes.forEach((node, index) => {
            try {
                // Validate node before rendering
                if (!node || typeof node !== 'object') {
                    console.error(`renderAllNodes: Invalid node at index ${index}:`, node);
                    return;
                }

                if (!node.id) {
                    console.error(`renderAllNodes: Node at index ${index} missing ID:`, node);
                    return;
                }

                this.renderNode(node);
                successfullyRendered++;
            } catch (error) {
                console.error(`renderAllNodes: Error rendering node at index ${index}:`, error, node);
                // Continue rendering other nodes even if one fails
            }
        });

        // Restore selection if there was one
        if (this.selectedNodeId) {
            try {
                this.showFloatingToolbar(this.selectedNodeId);
            } catch (error) {
                console.error('renderAllNodes: Error restoring selection:', error);
            }
        }

        // Update counters and save button state
        this.updateCounters();
        this.updateSaveButtonState();

        // Render edges after nodes are rendered
        setTimeout(() => {
            this.renderAllEdges();
        }, 100);

        console.log(`All nodes rendered: ${successfullyRendered}/${this.nodes.length} successful`);
    }

    ensureNodeEventListeners() {
        console.log('Ensuring node event listeners are attached...');

        this.nodes.forEach((node, index) => {
            const nodeElement = document.getElementById(`node-${node.id}`);
            if (!nodeElement) {
                console.warn(`Node element not found for node ${node.id}`);
                return;
            }

            const editBtn = nodeElement.querySelector('.edit-node-btn');
            if (editBtn) {
                console.log(`✅ Edit button found for node ${node.id}`);

                // Remove existing listeners to prevent duplicates
                editBtn.replaceWith(editBtn.cloneNode(true));
                const newEditBtn = nodeElement.querySelector('.edit-node-btn');

                // Add click listener
                newEditBtn.addEventListener('click', (e) => {
                    e.stopPropagation();
                    console.log('Edit clicked for node:', node.id);
                    this.editNode(node.id);
                });

                console.log(`✅ Edit button listener attached for node ${node.id}`);
            } else {
                console.warn(`❌ Edit button NOT found for node ${node.id}`);
            }
        });

        console.log('Node event listeners attachment complete');
    }



    renderAllEdges() {
        console.log('Rendering all edges. Total edges:', this.edges.length);

        // Clear existing edges from SVG
        if (this.svg) {
            const existingPaths = this.svg.querySelectorAll('path, g');
            existingPaths.forEach(path => path.remove());
        }

        // Render each edge
        this.edges.forEach((edge, index) => {
            try {
                this.renderEdge(edge);
            } catch (error) {
                console.error(`Error rendering edge ${index}:`, error, edge);
            }
        });

        console.log(`Edges rendered: ${this.edges.length}`);
    }

    showNotification(message, type = 'info') {
        const toast = document.createElement('div');
        const bgColor = type === 'success' ? 'bg-green-600' : type === 'error' ? 'bg-red-600' : 'bg-blue-600';
        const icon = type === 'success' ? 'fas fa-check-circle' : type === 'error' ? 'fas fa-exclamation-circle' : 'fas fa-info-circle';

        toast.className = `fixed top-4 right-4 ${bgColor} text-white px-4 py-2 rounded-lg shadow-lg z-50`;
        toast.innerHTML = `<i class="${icon} mr-2"></i>${message}`;

        document.body.appendChild(toast);
        setTimeout(() => toast.remove(), type === 'error' ? 5000 : 3000);
    }

    saveFlowchart() {
        console.log('saveFlowchart called with pathwayId:', this.pathwayId);

        if (!this.nodes || this.nodes.length === 0) {
            this.showNotification('No flowchart to save', 'warning');
            return;
        }

        // Update save button to show saving state
        const saveBtn = document.getElementById('saveFlowchart');
        const originalText = saveBtn ? saveBtn.textContent : 'Save Flowchart';
        if (saveBtn) {
            saveBtn.textContent = 'Saving...';
            saveBtn.disabled = true;
        }

        try {
            // Wrap nodes and edges inside flowchart_data as expected by backend
            const flowchartData = {
                nodes: this.nodes,
                edges: this.edges
            };

            console.log('Saving flowchart data:', flowchartData);
            console.log('Current pathway ID:', this.pathwayId);

            // Prepare request body with flowchart_data wrapper
            const requestBody = {
                flowchart_data: flowchartData,
                name: this.pathwayId ? 'Updated Flowchart' : 'New Flowchart',
                description: 'Flowchart created in Flow Builder',
                waba_id: window.waba_id || null // Always include current WABA ID
            };

            // Include id field if we have a pathway ID (for updates)
            if (this.pathwayId) {
                requestBody.id = this.pathwayId;
                console.log('Including id for update:', this.pathwayId);
            }
            
            console.log('Saving with WABA ID:', requestBody.waba_id);

            console.log('Final request body structure:', requestBody);
            console.log('Request body JSON:', JSON.stringify(requestBody, null, 2));

            fetch('/save-flowchart', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(requestBody)
            })
            .then(response => {
                console.log('Save response status:', response.status);
                return response.json();
            })
            .then(result => {
                console.log('Save response data:', result);

                // Reset save button
                if (saveBtn) {
                    saveBtn.textContent = originalText;
                    saveBtn.disabled = false;
                }

                if (result.success) {
                    // Store the pathway ID for future saves (in case this was a new flowchart)
                    if (result.pathway_id) {
                        this.pathwayId = result.pathway_id;
                        console.log('Stored pathway ID:', this.pathwayId);

                        // Update URL with pathway ID if not already present
                        const urlParams = new URLSearchParams(window.location.search);
                        if (!urlParams.get('id')) {
                            const newUrl = `${window.location.pathname}?id=${result.pathway_id}`;
                            window.history.replaceState({}, '', newUrl);
                            console.log('Updated URL with pathway ID:', newUrl);
                        }
                    }

                    this.markAsSaved();
                    const action = this.pathwayId ? 'updated' : 'saved';
                    this.showNotification(`✅ Flowchart ${action} successfully!`, 'success');
                } else {
                    console.error('Save failed:', result);
                    this.showNotification(`❌ Failed to save flowchart: ${result.message || 'Unknown error'}`, 'error');
                }
            })
            .catch(error => {
                console.error('Error saving flowchart:', error);
                
                // Reset save button
                if (saveBtn) {
                    saveBtn.textContent = originalText;
                    saveBtn.disabled = false;
                }
                
                this.showNotification(`❌ Failed to save flowchart: ${error.message}`, 'error');
            });
        } catch (error) {
            console.error('Error in saveFlowchart try block:', error);
            
            // Reset save button
            if (saveBtn) {
                saveBtn.textContent = originalText;
                saveBtn.disabled = false;
            }
            
            this.showNotification('❌ An unexpected error occurred during save.', 'error');
        }
    }

    applyAutoLayout() {
        if (typeof dagre === 'undefined') {
            this.showNotification('Auto layout library not loaded', 'error');
            return;
        }

        const g = new dagre.graphlib.Graph();
        g.setGraph({ rankdir: 'TB', nodesep: 100, ranksep: 150 });
        g.setDefaultEdgeLabel(() => ({}));

        // Add nodes to graph
        this.nodes.forEach(node => {
            g.setNode(node.id, { width: 240, height: 120 });
        });

        // Add edges to graph
        this.edges.forEach(edge => {
            g.setEdge(edge.source, edge.target);
        });

        // Run layout
        dagre.layout(g);

        // Apply positions
        this.nodes.forEach(node => {
            const nodeWithPosition = g.node(node.id);
            if (nodeWithPosition) {
                node.position.x = nodeWithPosition.x - 120; // Center the node
                node.position.y = nodeWithPosition.y - 60;
            }
        });

        this.renderAllNodes();
        this.renderAllEdges();
        this.showNotification('Auto layout applied!', 'success');
    }

    updatePathway() {
        this.showNotification('Pathway updated!', 'success');
    }

    centerView() {
        if (this.nodes.length === 0) return;

        // Calculate bounds of all nodes
        let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;

        this.nodes.forEach(node => {
            minX = Math.min(minX, node.position.x);
            minY = Math.min(minY, node.position.y);
            maxX = Math.max(maxX, node.position.x + 240); // Approximate node width
            maxY = Math.max(maxY, node.position.y + 120); // Approximate node height
        });

        // Calculate center point
        const centerX = (minX + maxX) / 2;
        const centerY = (minY + maxY) / 2;

        // Get canvas container dimensions
        const container = this.canvas.parentElement;
        const containerWidth = container.clientWidth;
        const containerHeight = container.clientHeight;

        // Calculate scroll position to center the flowchart
        const scrollLeft = centerX - containerWidth / 2;
        const scrollTop = centerY - containerHeight / 2;

        container.scrollLeft = Math.max(0, scrollLeft);
        container.scrollTop = Math.max(0, scrollTop);

        this.showNotification('View centered!', 'success');
    }

    zoomIn() {
        this.zoom = Math.min(this.zoom * 1.2, 3);
        this.applyZoom();
    }

    zoomOut() {
        this.zoom = Math.max(this.zoom / 1.2, 0.3);
        this.applyZoom();
    }

    resetZoom() {
        this.zoom = 1;
        this.applyZoom();
    }

    applyZoom() {
        this.canvas.style.transform = `scale(${this.zoom})`;
        this.canvas.style.setProperty('--zoom', this.zoom);
    }

    showJsonPreview() {
        const modal = document.getElementById('jsonPreviewModal');
        const content = document.getElementById('jsonContent');

        if (modal && content) {
            const flowchartData = {
                nodes: this.nodes,
                edges: this.edges
            };

            content.textContent = JSON.stringify(flowchartData, null, 2);
            modal.classList.remove('hidden');
        }
    }

    hideJsonPreviewModal() {
        const modal = document.getElementById('jsonPreviewModal');
        if (modal) {
            modal.classList.add('hidden');
        }
    }

    copyJsonToClipboard() {
        const content = document.getElementById('jsonContent');
        if (content) {
            navigator.clipboard.writeText(content.textContent).then(() => {
                this.showNotification('JSON copied to clipboard!', 'success');
            }).catch(err => {
                console.error('Failed to copy to clipboard:', err);
                this.showNotification('Failed to copy to clipboard', 'error');
            });
        }
    }

    exportJsonFile() {
        const flowchartData = {
            nodes: this.nodes,
            edges: this.edges
        };

        const dataStr = JSON.stringify(flowchartData, null, 2);
        const dataUri = 'data:application/json;charset=utf-8,'+ encodeURIComponent(dataStr);

        const exportFileDefaultName = 'flowchart.json';

        const linkElement = document.createElement('a');
        linkElement.setAttribute('href', dataUri);
        linkElement.setAttribute('download', exportFileDefaultName);
        linkElement.click();
    }

    showAddNodeDrawer() {
        const drawer = document.getElementById('addNodeDrawer');
        if (drawer) {
            drawer.classList.remove('translate-x-full');
            drawer.classList.add('translate-x-0');
        }
    }

    hideAddNodeDrawer() {
        const drawer = document.getElementById('addNodeDrawer');
        if (drawer) {
            drawer.classList.add('translate-x-full');
            drawer.classList.remove('translate-x-0');
        }
    }

    addNodeFromLibrary(nodeType) {
        // Calculate position for new node
        const x = Math.random() * 400 + 200;
        const y = Math.random() * 300 + 150;

        this.addNode(nodeType, x, y);
        this.markAsUnsaved();
    }

    filterNodeTypes(searchTerm) {
        const cards = document.querySelectorAll('.node-type-card');
        cards.forEach(card => {
            const text = card.textContent.toLowerCase();
            if (text.includes(searchTerm.toLowerCase())) {
                card.style.display = 'block';
            } else {
                card.style.display = 'none';
            }
        });
    }

    showEditNodeModal(nodeId) {
        const node = this.nodes.find(n => n.id === nodeId);
        if (!node) return;

        // Populate form fields
        const nodeTypeSelect = document.getElementById('nodeTypeSelect');
        const nodeTitleInput = document.getElementById('nodeTitleInput');
        const nodePromptInput = document.getElementById('nodePromptInput');
        const nodeTemperature = document.getElementById('nodeTemperature');

        if (nodeTypeSelect) nodeTypeSelect.value = node.type || 'default';
        if (nodeTitleInput) nodeTitleInput.value = node.data.name || '';
        if (nodePromptInput) nodePromptInput.value = node.data.prompt || '';
        if (nodeTemperature) nodeTemperature.value = node.data.modelOptions?.newTemperature || 0.7;

        // Show modal
        const modal = document.getElementById('editNodeModal');
        if (modal) {
            modal.classList.remove('hidden');
            modal.style.display = 'flex';
        }
    }

    hideNodeEditorDrawer() {
        const modal = document.getElementById('editNodeModal');
        if (modal) {
            modal.classList.add('hidden');
            modal.style.display = 'none';
        }
    }

    initializeModalListeners() {
        const closeBtn = document.getElementById('closeEditNodeModal');
        const cancelBtn = document.getElementById('cancelNodeEdit');
        const deleteBtn = document.getElementById('deleteNodeBtn');

        if (closeBtn) {
            closeBtn.addEventListener('click', () => this.hideNodeEditorDrawer());
        }
        if (cancelBtn) {
            cancelBtn.addEventListener('click', () => this.hideNodeEditorDrawer());
        }
        if (deleteBtn && this.selectedNode) {
            deleteBtn.addEventListener('click', () => {
                this.deleteNode(this.selectedNode.id);
                this.hideNodeEditorDrawer();
            });
        }
    }

    renderFlowchartFromJSON(flowchartData) {
        console.log('Loading flowchart from JSON:', flowchartData);

        if (!flowchartData || !flowchartData.nodes) {
            console.error('Invalid flowchart data');
            return;
        }

        // Clear existing flowchart
        this.nodes = [];
        this.edges = [];
        this.clearCanvas();

        // Load nodes
        this.nodes = flowchartData.nodes || [];
        this.edges = flowchartData.edges || [];

        // Render everything
        this.renderAllNodes();
        this.renderAllEdges();
        this.updateCounters();

        console.log('Flowchart loaded successfully');
    }

    // Canvas interaction methods
    handleCanvasMouseDown(e) {
        if (this.isShiftPressed || e.button === 1) { // Middle mouse button or Shift+click
            this.isPanning = true;
            this.panStart = { x: e.clientX, y: e.clientY };
            this.canvas.style.cursor = 'grabbing';
            e.preventDefault();
        }

        // Update temp edge if creating edge
        if (this.isCreatingEdge) {
            this.updateTempEdge(e.clientX, e.clientY);
        }
    }

    handleCanvasMouseMove(e) {
        if (this.isPanning) {
            const deltaX = e.clientX - this.panStart.x;
            const deltaY = e.clientY - this.panStart.y;

            const container = this.canvas.parentElement;
            container.scrollLeft -= deltaX;
            container.scrollTop -= deltaY;

            this.panStart = { x: e.clientX, y: e.clientY };
        }

        // Update temp edge if creating edge
        if (this.isCreatingEdge) {
            this.updateTempEdge(e.clientX, e.clientY);
        }
    }

    handleCanvasMouseUp(e) {
        if (this.isPanning) {
            this.isPanning = false;
            this.canvas.style.cursor = this.isShiftPressed ? 'grab' : 'default';
        }

        // Cancel edge creation if clicking on empty canvas
        if (this.isCreatingEdge && e.target === this.canvas) {
            this.cancelEdgeCreation();
        }
    }

    handleCanvasWheel(e) {
        if (e.ctrlKey || e.metaKey) {
            e.preventDefault();

            if (e.deltaY < 0) {
                this.zoomIn();
            } else {
                this.zoomOut();
            }
        }
    }

    // Touch event handlers for mobile support
    handleTouchStart(e) {
        if (e.touches.length === 1) {
            const touch = e.touches[0];
            this.panStart = { x: touch.clientX, y: touch.clientY };
        }
    }

    handleTouchMove(e) {
        if (e.touches.length === 1 && this.panStart) {
            e.preventDefault();
            const touch = e.touches[0];
            const deltaX = touch.clientX - this.panStart.x;
            const deltaY = touch.clientY - this.panStart.y;

            const container = this.canvas.parentElement;
            container.scrollLeft -= deltaX;
            container.scrollTop -= deltaY;

            this.panStart = { x: touch.clientX, y: touch.clientY };
        }
    }

    handleTouchEnd(e) {
        this.panStart = null;
    }

    // Gesture event handlers for Safari/WebKit
    handleGestureStart(e) {
        e.preventDefault();
    }

    handleGestureChange(e) {
        e.preventDefault();
        this.zoom = Math.max(0.3, Math.min(3, e.scale));
        this.applyZoom();
    }

    handleGestureEnd(e) {
        e.preventDefault();
    }

    renderEdge(edge){
        if (!edge || !edge.source || !edge.target) {
            console.warn('Invalid edge data:', edge);
            return;
        }

        // Find source and target nodes
        const sourceNode = document.querySelector(`[data-node-id="${edge.source}"]`);
        const targetNode = document.querySelector(`[data-node-id="${edge.target}"]`);

        if (!sourceNode || !targetNode) {
            console.warn(`Edge ${edge.id}: Source or target node not found`, {
                source: edge.source,
                target: edge.target,
                sourceFound: !!sourceNode,
                targetFound: !!targetNode
            });
            return;
        }

        // Get output port of source node and input port of target node
        const sourceOutputPort = sourceNode.querySelector('.output-port');
        const targetInputPort = targetNode.querySelector('.input-port');

        if (!sourceOutputPort || !targetInputPort) {
            console.warn(`Edge ${edge.id}: Ports not found`);
            return;
        }

        // Calculate port positions
        const sourceRect = sourceOutputPort.getBoundingClientRect();
        const targetRect = targetInputPort.getBoundingClientRect();
        const canvasRect = this.canvas.getBoundingClientRect();

        const sourceX = sourceRect.left + sourceRect.width/2 - canvasRect.left;
        const sourceY = sourceRect.top + sourceRect.height/2 - canvasRect.top;
        const targetX = targetRect.left + targetRect.width/2 - canvasRect.left;
        const targetY = targetRect.top + targetRect.height/2 - canvasRect.top;

        // Create SVG path with smooth curve
        const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');

        // Calculate control points for smooth Bezier curve
        const controlPointOffset = Math.abs(targetY - sourceY) * 0.5;
        const cp1X = sourceX;
        const cp1Y = sourceY + controlPointOffset;
        const cp2X = targetX;
        const cp2Y = targetY - controlPointOffset;

        // Create path data
        const pathData = `M ${sourceX} ${sourceY} C ${cp1X} ${cp1Y}, ${cp2X} ${cp2Y}, ${targetX} ${targetY}`;

        path.setAttribute('d', pathData);
        path.setAttribute('stroke', '#6b7280');
        path.setAttribute('stroke-width', '2');
        path.setAttribute('fill', 'none');
        path.setAttribute('marker-end', 'url(#arrowhead)');
        path.classList.add('edge-path');
        path.dataset.edgeId = edge.id;

        // Add click handler for edge editing
        path.addEventListener('click', (e) => {
            e.stopPropagation();
            this.editEdge(edge.id);
        });

        // Create edge label if it exists
        if (edge.data && edge.data.label) {
            const labelGroup = document.createElementNS('http://www.w3.org/2000/svg', 'g');
            labelGroup.classList.add('edge-label-group');

            // Calculate label position (midpoint of curve)
            const labelX = (sourceX + targetX) / 2;
            const labelY = (sourceY + targetY) / 2;

            // Create background rectangle for label (wider to accommodate pencil icon)
            const labelBg = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
            labelBg.setAttribute('x', labelX - 50);
            labelBg.setAttribute('y', labelY - 10);
            labelBg.setAttribute('width', 100);
            labelBg.setAttribute('height', 20);
            labelBg.setAttribute('fill', '#374151');
            labelBg.setAttribute('rx', 4);
            labelBg.setAttribute('stroke', '#6b7280');
            labelBg.setAttribute('stroke-width', '1');

            // Create label text (positioned slightly to the left to make room for icon)
            const labelText = document.createElementNS('http://www.w3.org/2000/svg', 'text');
            labelText.setAttribute('x', labelX - 8);
            labelText.setAttribute('y', labelY + 4);
            labelText.setAttribute('text-anchor', 'middle');
            labelText.setAttribute('fill', '#f9fafb');
            labelText.setAttribute('font-size', '12');
            labelText.textContent = edge.data.label;

            // Create pencil icon
            const pencilIcon = document.createElementNS('http://www.w3.org/2000/svg', 'text');
            pencilIcon.setAttribute('x', labelX + 25);
            pencilIcon.setAttribute('y', labelY + 4);
            pencilIcon.setAttribute('text-anchor', 'middle');
            pencilIcon.setAttribute('fill', '#9ca3af');
            pencilIcon.setAttribute('font-size', '10');
            pencilIcon.setAttribute('font-family', 'FontAwesome');
            pencilIcon.textContent = '✏️';
            pencilIcon.style.cursor = 'pointer';
            pencilIcon.style.pointerEvents = 'all'; // Ensure it receives clicks
            pencilIcon.classList.add('edge-pencil-icon');

            // Add hover effect to pencil icon
            pencilIcon.addEventListener('mouseenter', () => {
                pencilIcon.setAttribute('fill', '#ffffff');
            });
            pencilIcon.addEventListener('mouseleave', () => {
                pencilIcon.setAttribute('fill', '#9ca3af');
            });

            // Add click handler specifically to the pencil icon
            pencilIcon.addEventListener('click', (e) => {
                e.stopPropagation();
                e.preventDefault();
                console.log('🖊️ Pencil icon clicked for edge:', edge.id);
                this.editEdge(edge.id);
            });

            labelGroup.appendChild(labelBg);
            labelGroup.appendChild(labelText);
            labelGroup.appendChild(pencilIcon);

            // Also add click handler to the entire label for backward compatibility
            labelGroup.addEventListener('click', (e) => {
                e.stopPropagation();
                e.preventDefault();
                this.editEdge(edge.id);
            });

            this.svg.appendChild(labelGroup);
        }

        // Append path to SVG
        this.svg.appendChild(path);

        console.log(`Edge rendered: ${edge.source} -> ${edge.target}`);
    }

    // Create arrow marker for edge endpoints
    createArrowMarker() {
        if (!this.svg) return;

        // Check if marker already exists
        if (this.svg.querySelector('#arrowhead')) return;

        const defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs');
        const marker = document.createElementNS('http://www.w3.org/2000/svg', 'marker');

        marker.setAttribute('id', 'arrowhead');
        marker.setAttribute('markerWidth', '10');
        marker.setAttribute('markerHeight', '7');
        marker.setAttribute('refX', '9');
        marker.setAttribute('refY', '3.5');
        marker.setAttribute('orient', 'auto');

        const polygon = document.createElementNS('http://www.w3.org/2000/svg', 'polygon');
        polygon.setAttribute('points', '0 0, 10 3.5, 0 7');
        polygon.setAttribute('fill', '#6b7280');

        marker.appendChild(polygon);
        defs.appendChild(marker);
        this.svg.appendChild(defs);
    }

    // Convert old edge format to new format
    convertAllEdges() {
        this.edges.forEach(edge => {
            // Ensure edge has proper structure
            if (!edge.data) {
                edge.data = {
                    label: edge.label || 'Default Pathway',
                    description: edge.description || '',
                    alwaysPick: edge.alwaysPick !== undefined ? edge.alwaysPick : true,
                    isHighlighted: edge.isHighlighted || false,
                    condition: edge.condition || []
                };
            }

            // Ensure edge has proper ID
            if (!edge.id) {
                edge.id = `reactflow__edge-${edge.source}-${edge.target}`;
            }

            // Ensure edge has type
            if (!edge.type) {
                edge.type = 'custom';
            }
        });
    }

    updateCounters() {
        const nodeCountElement = document.getElementById('nodeCount');
        const edgeCountElement = document.getElementById('edgeCount');

        if (nodeCountElement) {
            nodeCountElement.textContent = this.nodes.length;
        }
        if (edgeCountElement) {
            edgeCountElement.textContent = this.edges.length;
        }

        console.log('Counters updated - Nodes:', this.nodes.length, 'Edges:', this.edges.length);
    }

    // Modal Management
    showAddNodeDrawer() {
        document.getElementById('addNodeDrawer').classList.remove('translate-x-full');
        document.getElementById('drawerOverlay').classList.remove('hidden');
    }

    hideAddNodeDrawer() {
        document.getElementById('addNodeDrawer').classList.add('translate-x-full');
        document.getElementById('drawerOverlay').classList.add('hidden');
    }

    addNodeFromLibrary(nodeType) {
        console.log('addNodeFromLibrary called with type:', nodeType);

        // Generate UUID
        const nodeId = this.generateUUID();
        console.log('Generated UUID:', nodeId);

        // Calculate position with some randomness but ensure it's visible
        const canvasContainer = document.getElementById('canvasContainer');
        const canvasWidth = canvasContainer.clientWidth || 800;
        const canvasHeight = canvasContainer.clientHeight || 600;
        const baseX = Math.min(400, canvasWidth * 0.3); // 30% from left, max 400
        const baseY = Math.min(200, canvasHeight * 0.2); // 20% from top, max 200
        const x = baseX + (Math.random() * 200 - 100); // Base position + random offset
        const y = baseY + (Math.random() * 200 - 100); // Base position + random offset

        console.log('New node position:', { x, y });

        let nodeData = {
            name: 'New Node',
            prompt: '',
            backgroundColor: 'rgb(34, 197, 94)',
            color: 'white'
        };

        switch(nodeType) {
            case 'default':
                nodeData.name = 'Default Node';
                nodeData.prompt = 'Hello! Thank you for calling. How can I help you today?';
                nodeData.backgroundColor = 'rgb(34, 197, 94)';
                break;
            case 'knowledge':
                nodeData.name = 'Knowledge Base';
                nodeData.prompt = 'Here is the information you requested...';
                nodeData.backgroundColor = 'rgb(147, 51, 234)';
                break;
            case 'transfer':
                nodeData.name = 'Transfer Call';
                nodeData.prompt = 'Let me transfer you to the appropriate department.';
                nodeData.backgroundColor = 'rgb(249, 115, 22)';
                break;
            case 'end':
                nodeData.name = 'End Call';
                nodeData.prompt = 'Thank you for calling. Have a great day!';
                nodeData.backgroundColor = 'rgb(239, 68, 68)';
                break;
        }

        const newNode = {
            id: nodeId,
            type: 'Default',
            position: { x, y },
            data: {
                name: nodeData.name,
                prompt: nodeData.prompt || "# Background\nDescribe the context for this conversation step. What has happened previously and what is the current situation?\n\n# Goal\nDefine the specific objective for this node. What should be accomplished in this step?\n\n# Tone\nDescribe the communication style and tone that should be used in this interaction.\n\n# Example\nProvide a concrete example of how this interaction should flow or what the response might look like.",
                extractVars: [],
                modelOptions: {
                    newTemperature: 0.7
                },
                skipUserResponse: false,
                disableRepeat: false,
                blockInterruptions: false,
                dynamicInterruption: true,
                conditionOverride: false,
                globalNode: false,
                loopCondition: false,
                pathwayExamples: [],
                dialogueExamples: [],
                conditionExamples: []
            },
            style: { backgroundColor: nodeData.backgroundColor, color: nodeData.color }
        };

        // Add to nodes array
        this.nodes.push(newNode);
        console.log('Node created:', newNode);
        console.log('Total nodes after addition:', this.nodes.length);

        // Call renderNode directly
        this.renderNode(newNode);

        this.updateCounters();

        console.log('Node addition complete');
        this.showNotification(`${nodeData.name} added successfully!`, 'success');
    }

    filterNodeTypes(searchTerm) {
        const nodeCards = document.querySelectorAll('.node-type-card');
        const lowerSearchTerm = searchTerm.toLowerCase();

        nodeCards.forEach(card => {
            const title = card.querySelector('h4').textContent.toLowerCase();
            const subtitle = card.querySelector('p').textContent.toLowerCase();

            if (title.includes(lowerSearchTerm) || subtitle.includes(lowerSearchTerm)) {
                card.style.display = 'flex';
            } else {
                card.style.display = 'none';
            }
        });
    }

    editNode(nodeId) {
        this.showEditNodeModal(nodeId);
    }

    showEditNodeModal(nodeId) {
        console.log('🎯 Showing Edit Node modal for node:', nodeId);

        // Remove any existing modal first
        const existingModal = document.getElementById('editNodeModal');
        if (existingModal) {
            existingModal.remove();
        }

        // Find the node data
        const node = this.nodes.find(n => n.id === nodeId);
        if (!node) {
            console.error('Node not found:', nodeId);
            this.showNotification('❌ Node not found', 'error');
            return;
        }

        // Create modal element with improved HTML structure
        const modal = document.createElement('div');
        modal.id = 'editNodeModal';
        modal.className = 'fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50';
        modal.style.zIndex = '999999';

        modal.innerHTML = `
            <div class="bg-gray-800 rounded-lg shadow-xl max-w-4xl w-full mx-4 max-h-[90vh] overflow-y-auto text-gray-100">
                <!-- Header -->
                <div class="flex items-center justify-between p-6 border-b border-gray-700">
                    <div class="flex items-center space-x-2">
                        <i class="fas fa-circle text-blue-500"></i>
                        <h3 class="text-lg font-semibold text-white">Edit Node - ${node.data?.name || 'Untitled'}</h3>
                    </div>
                    <button id="closeEditNodeModal" class="text-gray-400 hover:text-white">
                        <i class="fas fa-times"></i>
                    </button>
                </div>

                <!-- Content -->
                <div class="p-6 space-y-6">
                    <!-- Basic Node Properties -->
                    <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <!-- Node Type -->
                        <div>
                            <label class="block text-sm font-medium text-gray-300 mb-2">Node Type</label>
                            <select id="nodeTypeSelect" class="w-full bg-gray-700 border border-gray-600 text-white px-3 py-2 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500">
                                <option value="default">Default</option>
                                <option value="greeting">Greeting</option>
                                <option value="response">Knowledge Base</option>
                                <option value="transfer">Transfer Call</option>
                                <option value="end-call">End Call</option>
                            </select>
                        </div>

                        <!-- Node Name -->
                        <div>
                            <label class="block text-sm font-medium text-gray-300 mb-2">Node Name</label>
                            <input type="text" id="nodeTitleInput" class="w-full bg-gray-700 border border-gray-600 text-white px-3 py-2 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500" placeholder="Enter node name">
                        </div>
                    </div>

                    <!-- Prompt -->
                    <div>
                        <label class="block text-sm font-medium text-gray-300 mb-2">Prompt</label>
                        <textarea id="nodePromptInput" rows="4" class="w-full bg-gray-700 border border-gray-600 text-white px-3 py-2 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500" placeholder="Enter the conversation prompt..."></textarea>
                    </div>

                    <!-- Loop Condition -->
                    <div class="bg-gray-700 p-4 rounded-lg">
                        <div class="flex items-center justify-between mb-2">
                            <label class="text-sm font-medium text-gray-300">Loop Condition</label>
                            <input type="checkbox" id="loopConditionToggle" class="w-5 h-5 text-blue-600 bg-gray-600 border-gray-500 rounded focus:ring-blue-500">
                        </div>
                        <p class="text-xs text-gray-400 mb-3">Describe when the agent should move to the next node or stay on this node.</p>
                        <textarea id="loopConditionInput" rows="2" class="w-full bg-gray-600 border border-gray-500 text-white px-3 py-2 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 hidden" placeholder="Example: The condition is achieved once you have gotten the user's name."></textarea>
                    </div>

                    <!-- Global Node -->
                    <div class="bg-gray-700 p-4 rounded-lg">
                        <div class="flex items-center justify-between">
                            <div>
                                <label class="text-sm font-medium text-gray-300">Global Node</label>
                                <p class="text-sm text-gray-400">Make this node accessible from any other node</p>
                            </div>
                            <input type="checkbox" id="globalNodeToggle" class="w-5 h-5 text-blue-600 bg-gray-600 border-gray-500 rounded focus:ring-blue-500">
                        </div>
                    </div>

                    <!-- Advanced Options -->
                    <div class="border-t border-gray-700 pt-6">
                        <button type="button" id="advancedOptionsToggle" class="flex items-center justify-between w-full text-left mb-4">
                            <span class="text-lg font-medium text-gray-300">Advanced Options</span>
                            <i class="fas fa-chevron-down text-gray-400 transition-transform duration-200"></i>
                        </button>

                        <div id="advancedOptionsContent" class="hidden space-y-4">
                            <!-- Temperature -->
                            <div>
                                <label class="block text-sm font-medium text-gray-300 mb-2">Temperature (0.0 - 1.0)</label>
                                <input type="number" id="nodeTemperature" min="0" max="1" step="0.1" class="w-full bg-gray-700 border border-gray-600 text-white px-3 py-2 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500" value="0.7">
                            </div>

                            <!-- Advanced Toggles -->
                            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                                <!-- Dynamic Interruption -->
                                <div class="bg-gray-700 p-3 rounded">
                                    <div class="flex items-center justify-between mb-1">
                                        <label class="text-sm font-medium text-gray-300">Dynamic Interruption</label>
                                        <input type="checkbox" id="dynamicInterruptionToggle" class="w-4 h-4 text-blue-600 bg-gray-600 border-gray-500 rounded">
                                    </div>
                                    <p class="text-xs text-gray-400">Update interruption threshold from this node</p>
                                </div>

                                <!-- Skip User Response -->
                                <div class="bg-gray-700 p-3 rounded">
                                    <div class="flex items-center justify-between mb-1">
                                        <label class="text-sm font-medium text-gray-300">Skip User Response</label>
                                        <input type="checkbox" id="skipUserResponseToggle" class="w-4 h-4 text-blue-600 bg-gray-600 border-gray-500 rounded">
                                    </div>
                                    <p class="text-xs text-gray-400">Continue without waiting for user response</p>
                                </div>

                                <!-- Block Interruptions -->
                                <div class="bg-gray-700 p-3 rounded">
                                    <div class="flex items-center justify-between mb-1">
                                        <label class="text-sm font-medium text-gray-300">Block Interruptions</label>
                                        <input type="checkbox" id="blockInterruptionsToggle" class="w-4 h-4 text-blue-600 bg-gray-600 border-gray-500 rounded">
                                    </div>
                                    <p class="text-xs text-gray-400">Prevent user interruptions</p>
                                </div>

                                <!-- Disable Repeat -->
                                <div class="bg-gray-700 p-3 rounded">
                                    <div class="flex items-center justify-between mb-1">
                                        <label class="text-sm font-medium text-gray-300">Disable Repeat on Silence</label>
                                        <input type="checkbox" id="disableRepeatToggle" class="w-4 h-4 text-blue-600 bg-gray-600 border-gray-500 rounded">
                                    </div>
                                    <p class="text-xs text-gray-400">Don't repeat node during silence</p>
                                </div>

                                <!-- Condition Override -->
                                <div class="bg-gray-700 p-3 rounded">
                                    <div class="flex items-center justify-between mb-1">
                                        <label class="text-sm font-medium text-gray-300">Condition Override</label>
                                        <input type="checkbox" id="conditionOverrideToggle" class="w-4 h-4 text-blue-600 bg-gray-600 border-gray-500 rounded">
                                    </div>
                                    <p class="text-xs text-gray-400">Override global pathway conditions</p>
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- Extract Chat Info Variables -->
                    <div class="border-t border-gray-700 pt-6">
                        <div class="flex items-center justify-between mb-4">
                            <div>
                                <label class="text-lg font-medium text-gray-300">Extract Chat Info Variables</label>
                                <p class="text-sm text-gray-400">Extract and store specific information from user responses</p>
                            </div>
                            <input type="checkbox" id="extractVariablesToggle" class="w-5 h-5 text-blue-600 bg-gray-600 border-gray-500 rounded focus:ring-blue-500">
                        </div>

                        <div id="extractVariablesContent" class="hidden space-y-4">
                            <!-- Variables List -->
                            <div>
                                <div class="flex items-center justify-between mb-3">
                                    <label class="text-sm font-medium text-gray-300">Variables</label>
                                    <button type="button" id="addVariableBtn" class="bg-blue-600 hover:bg-blue-700 text-white px-3 py-1 rounded text-sm">+ Add Variable</button>
                                </div>
                                <div id="variablesList" class="space-y-2">
                                    <!-- Variables will be added here dynamically -->
                                </div>
                            </div>

                            <!-- Extraction Settings -->
                            <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                                <div>
                                    <label class="block text-sm font-medium text-gray-300 mb-2">Extraction Prompt</label>
                                    <select id="extractionPromptSelect" class="w-full bg-gray-700 border border-gray-600 text-white px-3 py-2 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500">
                                        <option value="default">Default extraction prompt</option>
                                        <option value="detailed">Detailed extraction prompt</option>
                                        <option value="custom">Custom prompt</option>
                                    </select>
                                </div>

                                <div class="flex items-center">
                                    <input type="checkbox" id="ignorePreviouslyExtracted" class="w-4 h-4 text-blue-600 bg-gray-600 border-gray-500 rounded mr-2">
                                    <label class="text-sm text-gray-300">Ignore Previously Extracted</label>
                                </div>
                            </div>

                            <!-- Custom Extraction Prompt -->
                            <div id="customExtractionPromptDiv" class="hidden">
                                <label class="block text-sm font-medium text-gray-300 mb-2">Custom Extraction Prompt</label>
                                <textarea id="customExtractionPrompt" rows="3" class="w-full bg-gray-700 border border-gray-600 text-white px-3 py-2 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500" placeholder="Enter custom extraction prompt..."></textarea>
                            </div>
                        </div>
                    </div>

                    <!-- Node Tagging -->
                    <div class="border-t border-gray-700 pt-6">
                        <h4 class="text-lg font-medium text-gray-300 mb-4">Node Tagging</h4>
                        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div>
                                <label class="block text-sm font-medium text-gray-300 mb-2">Tag Name</label>
                                <input type="text" id="nodeTagName" class="w-full bg-gray-700 border border-gray-600 text-white px-3 py-2 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500" placeholder="Enter tag name">
                            </div>
                            <div>
                                <label class="block text-sm font-medium text-gray-300 mb-2">Tag Color</label>
                                <input type="color" id="nodeTagColor" class="w-16 h-10 border border-gray-500 rounded cursor-pointer" value="#000000">
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Footer -->
                <div class="flex items-center justify-between p-6 border-t border-gray-700">
                    <button id="deleteNodeBtn" class="px-4 py-2 text-sm bg-red-600 hover:bg-red-700 text-white rounded-lg">
                        <i class="fas fa-trash mr-2"></i>Delete Node
                    </button>
                    <div class="flex items-center space-x-3">
                        <button id="cancelNodeEdit" class="px-4 py-2 text-sm bg-gray-600 hover:bg-gray-700 text-white rounded-lg">Cancel</button>
                        <button id="saveNodeEdit" class="px-4 py-2 text-sm bg-blue-600 hover:bg-blue-700 text-white rounded-lg">Save Changes</button>
                    </div>
                </div>
            </div>
        `;

        // Add modal to body
        document.body.appendChild(modal);
        document.body.style.overflow = 'hidden';

        // Set up all event listeners
        this.setupModalEventListeners(modal, nodeId, node);

        // Load node data into form
        this.loadNodeDataIntoForm(modal, node);

        console.log('✅ Edit Node modal displayed successfully');
    }

    setupModalEventListeners(modal, nodeId, node) {
        // Close button
        const closeBtn = modal.querySelector('#closeEditNodeModal');
        if (closeBtn) {
            closeBtn.addEventListener('click', () => {
                this.closeEditModal(modal);
            });
        }

        // Cancel button
        const cancelBtn = modal.querySelector('#cancelNodeEdit');
        if (cancelBtn) {
            cancelBtn.addEventListener('click', () => {
                this.closeEditModal(modal);
            });
        }

        // Save button
        const saveBtn = modal.querySelector('#saveNodeEdit');
        if (saveBtn) {
            saveBtn.addEventListener('click', () => {
                this.saveNodeFromModal(modal, nodeId);
            });
        }

        // Delete button
        const deleteBtn = modal.querySelector('#deleteNodeBtn');
        if (deleteBtn) {
            deleteBtn.addEventListener('click', () => {
                if (confirm('Are you sure you want to delete this node?')) {
                    this.deleteNode(nodeId);
                    this.closeEditModal(modal);
                }
            });
        }

        // Loop condition toggle
        const loopToggle = modal.querySelector('#loopConditionToggle');
        const loopInput = modal.querySelector('#loopConditionInput');
        if (loopToggle && loopInput) {
            loopToggle.addEventListener('change', () => {
                if (loopToggle.checked) {
                    loopInput.classList.remove('hidden');
                } else {
                    loopInput.classList.add('hidden');
                }
            });
        }

        // Advanced options toggle
        const advancedToggle = modal.querySelector('#advancedOptionsToggle');
        const advancedContent = modal.querySelector('#advancedOptionsContent');
        if (advancedToggle && advancedContent) {
            advancedToggle.addEventListener('click', () => {
                const isHidden = advancedContent.classList.contains('hidden');
                if (isHidden) {
                    advancedContent.classList.remove('hidden');
                    advancedToggle.querySelector('i').style.transform = 'rotate(180deg)';
                } else {
                    advancedContent.classList.add('hidden');
                    advancedToggle.querySelector('i').style.transform = 'rotate(0deg)';
                }
            });
        }

        // Extract variables toggle
        const extractToggle = modal.querySelector('#extractVariablesToggle');
        const extractContent = modal.querySelector('#extractVariablesContent');
        if (extractToggle && extractContent) {
            extractToggle.addEventListener('change', () => {
                if (extractToggle.checked) {
                    extractContent.classList.remove('hidden');
                } else {
                    extractContent.classList.add('hidden');
                }
            });
        }

        // Add variable button
        const addVariableBtn = modal.querySelector('#addVariableBtn');
        if (addVariableBtn) {
            addVariableBtn.addEventListener('click', () => {
                this.addVariableToModal(modal);
            });
        }

        // Extraction prompt select
        const extractionPromptSelect = modal.querySelector('#extractionPromptSelect');
        const customPromptDiv = modal.querySelector('#customExtractionPromptDiv');
        if (extractionPromptSelect && customPromptDiv) {
            extractionPromptSelect.addEventListener('change', () => {
                if (extractionPromptSelect.value === 'custom') {
                    customPromptDiv.classList.remove('hidden');
                } else {
                    customPromptDiv.classList.add('hidden');
                }
            });
        }

        // Close on escape key
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && modal.style.display !== 'none') {
                this.closeEditModal(modal);
            }
        });

        // Close on backdrop click
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                this.closeEditModal(modal);
            }
        });
    }

    loadNodeDataIntoForm(modal, node) {
        console.log('Loading node data into form:', node);

        // Basic fields
        const nodeTypeSelect = modal.querySelector('#nodeTypeSelect');
        const nodeTitleInput = modal.querySelector('#nodeTitleInput');
        const nodePromptInput = modal.querySelector('#nodePromptInput');
        const loopConditionToggle = modal.querySelector('#loopConditionToggle');
        const loopConditionInput = modal.querySelector('#loopConditionInput');
        const globalNodeToggle = modal.querySelector('#globalNodeToggle');
        const nodeTagName = modal.querySelector('#nodeTagName');
        const nodeTagColor = modal.querySelector('#nodeTagColor');

        if (nodeTypeSelect) nodeTypeSelect.value = node.type || 'default';
        if (nodeTitleInput) nodeTitleInput.value = node.data?.name || '';
        if (nodePromptInput) nodePromptInput.value = node.data?.prompt || '';
        if (loopConditionToggle) loopConditionToggle.checked = node.data?.loopCondition || false;
        if (loopConditionInput) loopConditionInput.value = node.data?.loopConditionText || '';
        if (globalNodeToggle) globalNodeToggle.checked = node.data?.globalNode || false;
        if (nodeTagName) nodeTagName.value = node.data?.tagName || '';
        if (nodeTagColor) nodeTagColor.value = node.data?.tagColor || '#000000';

        // Show loop condition input if enabled
        if (loopConditionToggle?.checked && loopConditionInput) {
            loopConditionInput.classList.remove('hidden');
        }

        // Advanced options
        const nodeTemperature = modal.querySelector('#nodeTemperature');
        const dynamicInterruptionToggle = modal.querySelector('#dynamicInterruptionToggle');
        const skipUserResponseToggle = modal.querySelector('#skipUserResponseToggle');
        const blockInterruptionsToggle = modal.querySelector('#blockInterruptionsToggle');
        const disableRepeatToggle = modal.querySelector('#disableRepeatToggle');
        const conditionOverrideToggle = modal.querySelector('#conditionOverrideToggle');

        if (nodeTemperature) nodeTemperature.value = node.data?.modelOptions?.newTemperature || 0.7;
        if (dynamicInterruptionToggle) dynamicInterruptionToggle.checked = node.data?.dynamicInterruption || false;
        if (skipUserResponseToggle) skipUserResponseToggle.checked = node.data?.skipUserResponse || false;
        if (blockInterruptionsToggle) blockInterruptionsToggle.checked = node.data?.blockInterruptions || false;
        if (disableRepeatToggle) disableRepeatToggle.checked = node.data?.disableRepeat || false;
        if (conditionOverrideToggle) conditionOverrideToggle.checked = node.data?.conditionOverride || false;

        // Extract variables
        const extractVariablesToggle = modal.querySelector('#extractVariablesToggle');
        const extractContent = modal.querySelector('#extractVariablesContent');
        const extractionPromptSelect = modal.querySelector('#extractionPromptSelect');
        const customExtractionPrompt = modal.querySelector('#customExtractionPrompt');
        const ignorePreviouslyExtracted = modal.querySelector('#ignorePreviouslyExtracted');

        const hasExtractVars = node.data?.extractVars && node.data.extractVars.length > 0;

        if (extractVariablesToggle) {
            extractVariablesToggle.checked = hasExtractVars;
            if (hasExtractVars && extractContent) {
                extractContent.classList.remove('hidden');

                // Load existing variables
                node.data.extractVars.forEach(variable => {
                    this.addVariableToModal(modal);
                    const variableItems = modal.querySelectorAll('#variablesList .variable-item');
                    const lastItem = variableItems[variableItems.length - 1];

                    if (lastItem) {
                        const fieldInput = lastItem.querySelector('.variable-field-input');
                        const typeSelect = lastItem.querySelector('.variable-type-select');
                        const descriptionInput = lastItem.querySelector('.variable-description-input');

                        if (fieldInput) fieldInput.value = variable.field || '';
                        if (typeSelect) typeSelect.value = variable.type || 'String';
                        if (descriptionInput) descriptionInput.value = variable.description || '';
                    }
                });

                // Load extraction settings
                if (extractionPromptSelect && node.data.extractSettings) {
                    extractionPromptSelect.value = node.data.extractSettings.extractionPrompt || 'default';

                    // Show custom prompt if selected
                    if (extractionPromptSelect.value === 'custom') {
                        const customPromptDiv = modal.querySelector('#customExtractionPromptDiv');
                        if (customPromptDiv) customPromptDiv.classList.remove('hidden');
                    }
                }

                if (customExtractionPrompt && node.data.extractSettings) {
                    customExtractionPrompt.value = node.data.extractSettings.customPrompt || '';
                }

                if (ignorePreviouslyExtracted && node.data.extractSettings) {
                    ignorePreviouslyExtracted.checked = node.data.extractSettings.ignorePreviouslyExtracted || false;
                }
            }
        }

        console.log('✅ Node data loaded into form successfully');
    }

    closeEditModal(modal) {
        modal.remove();
        document.body.style.overflow = 'auto';
        this.hideFloatingToolbar();
        console.log('✅ Edit modal closed');
    }

    saveNodeFromModal(modal, nodeId) {
        console.log('Saving node from modal:', nodeId);

        const node = this.nodes.find(n => n.id === nodeId);
        if (!node) {
            console.error('Node not found:', nodeId);
            return;
        }

        // Initialize data objects if they don't exist
        if (!node.data) node.data = {};
        if (!node.data.modelOptions) node.data.modelOptions = {};

        // Get form values and update node
        const nodeTypeSelect = modal.querySelector('#nodeTypeSelect');
        const nodeTitleInput = modal.querySelector('#nodeTitleInput');
        const nodePromptInput = modal.querySelector('#nodePromptInput');
        const loopConditionToggle = modal.querySelector('#loopConditionToggle');
        const loopConditionInput = modal.querySelector('#loopConditionInput');
        const globalNodeToggle = modal.querySelector('#globalNodeToggle');
        const nodeTagName = modal.querySelector('#nodeTagName');
        const nodeTagColor = modal.querySelector('#nodeTagColor');

        // Update basic fields
        if (nodeTypeSelect) node.type = nodeTypeSelect.value;
        if (nodeTitleInput) node.data.name = nodeTitleInput.value;
        if (nodePromptInput) node.data.prompt = nodePromptInput.value;
        if (loopConditionToggle) node.data.loopCondition = loopConditionToggle.checked;
        if (loopConditionInput) node.data.loopConditionText = loopConditionInput.value;
        if (globalNodeToggle) node.data.globalNode = globalNodeToggle.checked;
        if (nodeTagName) node.data.tagName = nodeTagName.value;
        if (nodeTagColor) node.data.tagColor = nodeTagColor.value;

        // Update advanced options
        const nodeTemperature = modal.querySelector('#nodeTemperature');
        const dynamicInterruptionToggle = modal.querySelector('#dynamicInterruptionToggle');
        const skipUserResponseToggle = modal.querySelector('#skipUserResponseToggle');
        const blockInterruptionsToggle = modal.querySelector('#blockInterruptionsToggle');
        const disableRepeatToggle = modal.querySelector('#disableRepeatToggle');
        const conditionOverrideToggle = modal.querySelector('#conditionOverrideToggle');

        if (nodeTemperature) node.data.modelOptions.newTemperature = parseFloat(nodeTemperature.value) || 0.7;
        if (dynamicInterruptionToggle) node.data.dynamicInterruption = dynamicInterruptionToggle.checked;
        if (skipUserResponseToggle) node.data.skipUserResponse = skipUserResponseToggle.checked;
        if (blockInterruptionsToggle) node.data.blockInterruptions = blockInterruptionsToggle.checked;
        if (disableRepeatToggle) node.data.disableRepeat = disableRepeatToggle.checked;
        if (conditionOverrideToggle) node.data.conditionOverride = conditionOverrideToggle.checked;

        // Update extract variables
        const extractVariablesToggle = modal.querySelector('#extractVariablesToggle');
        const extractionPromptSelect = modal.querySelector('#extractionPromptSelect');
        const customExtractionPrompt = modal.querySelector('#customExtractionPrompt');
        const ignorePreviouslyExtracted = modal.querySelector('#ignorePreviouslyExtracted');

        if (extractVariablesToggle?.checked) {
            // Collect variables
            const variables = [];
            const variableItems = modal.querySelectorAll('.variable-item');
            variableItems.forEach(item => {
                const fieldInput = item.querySelector('.variable-field-input');
                const typeSelect = item.querySelector('.variable-type-select');
                const descriptionInput = item.querySelector('.variable-description-input');

                if (fieldInput?.value.trim()) {
                    variables.push({
                        field: fieldInput.value.trim(),
                        type: typeSelect?.value || 'String',
                        description: descriptionInput?.value.trim() || '',
                        spellingPrecision: item.querySelector('.spelling-precision-toggle')?.checked || false
                    });
                }
            });

            node.data.extractVars = variables;

            // Save extraction settings
            node.data.extractSettings = {
                extractionPrompt: extractionPromptSelect?.value || 'default',
                customPrompt: customExtractionPrompt?.value || '',
                ignorePreviouslyExtracted: ignorePreviouslyExtracted?.checked || false
            };
        } else {
            // Clear extraction data if disabled
            delete node.data.extractVars;
            delete node.data.extractSettings;
        }

        // Update node style based on type
        const config = this.getNodeConfig(node.type);
        if (config && config.style) {
            node.style = {
                backgroundColor: config.style.backgroundColor,
                color: config.style.color
            };
        }

        console.log('Updated node data:', {
            id: node.id,
            name: node.data.name,
            prompt: node.data.prompt,
            type: node.type
        });

        // Re-render the node
        this.renderAllNodes();
        this.ensureNodeEventListeners();
        this.renderAllEdges();

        // Mark as unsaved and close modal
        this.markAsUnsaved();
        this.closeEditModal(modal);

        // Show success notification
        this.showNotification('✅ Node updated successfully!', 'success');

        console.log('✅ Node saved successfully:', node);
    }

    addVariableToModal(modal) {
        const variablesList = modal.querySelector('#variablesList');
        if (!variablesList) return;

        const variableItem = document.createElement('div');
        variableItem.className = 'variable-item flex gap-2 items-center p-3 bg-gray-700 rounded';

        variableItem.innerHTML = `
            <input type="text" class="variable-field-input flex-1 bg-gray-600 border border-gray-500 text-white px-2 py-1 rounded text-sm" placeholder="Variable name">
            <select class="variable-type-select bg-gray-600 border border-gray-500 text-white px-2 py-1 rounded text-sm">
                <option value="String">String</option>
                <option value="Number">Number</option>
                <option value="Boolean">Boolean</option>
                <option value="Date">Date</option>
            </select>
            <input type="text" class="variable-description-input flex-1 bg-gray-600 border border-gray-500 text-white px-2 py-1 rounded text-sm" placeholder="Description">
            <button type="button" class="remove-variable-btn bg-red-600 hover:bg-red-700 text-white px-2 py-1 rounded text-sm">×</button>
        `;

        // Add remove functionality
        const removeBtn = variableItem.querySelector('.remove-variable-btn');
        if (removeBtn) {
            removeBtn.addEventListener('click', () => {
                variableItem.remove();
            });
        }

        variablesList.appendChild(variableItem);
    }

    toggleAdvancedSettings() {
        const panel = document.getElementById('advancedSettingsPanel');
        const icon = document.querySelector('#toggleAdvancedSettings i');

        if (panel) {
            panel.classList.toggle('hidden');
            if (icon) {
                icon.classList.toggle('fa-chevron-down');
                icon.classList.toggle('fa-chevron-up');
            }
        }
    }

    handleExtractionPromptChange(value) {
        const customPrompt = document.getElementById('customExtractionPrompt');
        if (customPrompt) {
            customPrompt.style.display = value === 'custom' ? 'block' : 'none';
            customPrompt.classList.toggle('hidden', value !== 'custom');
        }
    }

    // Edge condition methods
    toggleAdvancedTab() {
        const content = document.getElementById('advancedTabContent');
        const icon = document.querySelector('#toggleAdvancedTab i');

        if (content) {
            content.classList.toggle('hidden');
            if (icon) {
                icon.classList.toggle('fa-chevron-down');
                icon.classList.toggle('fa-chevron-up');
            }
        }
    }

    addCondition() {
        const template = document.getElementById('conditionTemplate');
        const container = document.getElementById('conditionsContainer');

        if (!template || !container) return;

        const clone = template.cloneNode(true);
        clone.id = '';
        clone.classList.remove('hidden');

        // Add event listeners to the new condition
        this.setupConditionEventListeners(clone);

        container.appendChild(clone);

        // Add animation
        clone.style.opacity = '0';
        clone.style.transform = 'translateY(-10px)';

        setTimeout(() => {
            clone.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
            clone.style.opacity = '1';
            clone.style.transform = 'translateY(0)';
        }, 10);
    }

    // Get variables from all nodes for condition dropdown
    getAvailableVariables() {
        const variables = [];
        this.nodes.forEach(node => {
            if (node.data.extractVars) {
                node.data.extractVars.forEach(variable => {
                    variables.push(variable.field);
                });
            }
        });
        return variables;
    }

    // Load node data into the edit form
    loadNodeDataIntoEditForm(node) {
        // Basic node data
        document.getElementById('nodeTypeSelect').value = node.type || 'default';
        document.getElementById('nodeTitleInput').value = node.data.name || '';
        document.getElementById('nodePromptInput').value = node.data.prompt || '';

        // Logic & Flags
        const loopConditionToggle = document.getElementById('loopConditionToggle');
        const loopConditionInput = document.getElementById('loopConditionInput');
        const globalNodeToggle = document.getElementById('globalNodeToggle');

        if (loopConditionToggle) {
            loopConditionToggle.checked = node.data.loopCondition ? true : false;
            if (loopConditionToggle.checked && loopConditionInput) {
                loopConditionInput.classList.remove('hidden');
                loopConditionInput.value = node.data.loopCondition || '';
            } else if (loopConditionInput) {
                loopConditionInput.classList.add('hidden');
            }
        }

        if (globalNodeToggle) {
            globalNodeToggle.checked = node.data.globalNode || false;
        }

        // Advanced options
        const advancedToggles = [
            'dynamicInterruptionToggle',
            'skipUserResponseToggle',
            'blockInterruptionsToggle',
            'disableRepeatToggle',
            'conditionOverrideToggle'
        ];

        advancedToggles.forEach(toggleId => {
            const toggle = document.getElementById(toggleId);
            if (toggle) {
                const property = toggleId.replace('Toggle', '');
                toggle.checked = node.data[property] || false;
            }
        });

        // Temperature
        const nodeTemperature = document.getElementById('nodeTemperature');
        if (nodeTemperature) {
            nodeTemperature.value = node.data.temperature || 0.2;
        }

        // Variable extraction data
        const extractVarsToggle = document.getElementById('extractVarsToggle');
        const hasExtractVars = node.data.extractVars && node.data.extractVars.length > 0;

        if (extractVarsToggle) {
            extractVarsToggle.checked = hasExtractVars;
            this.toggleVariablesPanel(hasExtractVars);
        }

        // Clear existing variables
        const variablesList = document.getElementById('variablesList');
        if (variablesList) {
            variablesList.innerHTML = '';
        }

        // Load variables if they exist
        if (node.data.extractVars) {
            node.data.extractVars.forEach(variable => {
                this.addVariable();
                const variableItems = document.querySelectorAll('#variablesList .variable-item');
                const lastItem = variableItems[variableItems.length - 1];

                if (lastItem) {
                    lastItem.querySelector('.variable-field-input').value = variable.field || '';
                    lastItem.querySelector('.variable-type-select').value = variable.type || 'String';
                    lastItem.querySelector('.variable-description-input').value = variable.description || '';
                    lastItem.querySelector('.spelling-precision-toggle').checked = variable.spellingPrecision || false;
                }
            });
        }

        // Load extraction settings
        if (node.data.extractSettings) {
            const extractionPromptSelect = document.getElementById('extractionPromptSelect');
            const customExtractionPrompt = document.getElementById('customExtractionPrompt');
            const ignorePreviouslyExtracted = document.getElementById('ignorePreviouslyExtracted');

            if (extractionPromptSelect) {
                extractionPromptSelect.value = node.data.extractSettings.extractionPrompt || '';
                this.handleExtractionPromptChange(extractionPromptSelect.value);
            }

            if (customExtractionPrompt && node.data.extractSettings.extractionPrompt === 'custom') {
                customExtractionPrompt.value = node.data.extractSettings.customPrompt || '';
            }

            if (ignorePreviouslyExtracted) {
                ignorePreviouslyExtracted.checked = node.data.extractSettings.ignorePreviouslyExtracted || false;
            }
        }

        // Node tagging
        const nodeTagName = document.getElementById('nodeTagName');
        const nodeTagColor = document.getElementById('nodeTagColor');

        if (nodeTagName) {
            nodeTagName.value = node.data.tagName || '';
        }
        if (nodeTagColor) {
            nodeTagColor.value = node.data.tagColor || '#000000';
        }

        // Update variable count
        this.updateVariableCount();
    }

    editEdge(edgeId) {
        console.log('🎯 editEdge called with ID:', edgeId);
        const edge = this.edges.find(e => e.id === edgeId);
        if (!edge) {
            console.error('Edge not found:', edgeId);
            this.showNotification('❌ Edge not found', 'error');
            return;
        }

        console.log('✅ Found edge:', edge);
        console.log('Edge data:', edge.data);

        // Close any open edit modal
        const existingModal = document.getElementById('editNodeModal');
        if (existingModal) {
            existingModal.remove();
            document.body.style.overflow = 'auto';
        }

        // Hide all action buttons to prevent conflicts
        this.hideAllActionButtons();

        // Set current edge being edited
        this.currentEdgeEditing = edgeId;

        // Get the drawer element
        const drawer = document.getElementById('edgeEditorDrawer');
        if (!drawer) {
            console.error('❌ Edge editor drawer not found!');
            this.showNotification('❌ Edge editor not available', 'error');
            return;
        }

        console.log('📊 Drawer element found:', drawer);
        console.log('Drawer classes before opening:', drawer.className);

        // Load basic edge data into form inputs
        const edgeLabelInput = document.getElementById('edgeLabelInput');
        const edgeDescriptionInput = document.getElementById('edgeDescriptionInput');
        const alwaysPickToggle = document.getElementById('alwaysPickToggle');

        console.log('📝 Populating form inputs...');
        if (edgeLabelInput) {
            edgeLabelInput.value = edge.data.label || 'Default Pathway';
            console.log('Set label input:', edgeLabelInput.value);
        }
        if (edgeDescriptionInput) {
            edgeDescriptionInput.value = edge.data.description || '';
            console.log('Set description input:', edgeDescriptionInput.value);
        }
        if (alwaysPickToggle) {
            alwaysPickToggle.checked = edge.data.alwaysPick || false;
            console.log('Set always pick toggle:', alwaysPickToggle.checked);
        }

        // Show drawer with proper CSS classes
        console.log('🎬 Opening drawer...');
        drawer.style.display = 'flex'; // Ensure it's displayed
        drawer.classList.remove('translate-x-full');
        drawer.classList.add('translate-x-0');
        drawer.classList.add('show-drawer');
        
        console.log('Drawer classes after opening:', drawer.className);

        // Switch to pathway tab first
        this.switchEdgeEditorTab('pathway');

        // Wait for drawer to be visible, then render conditions
        setTimeout(() => {
            this.renderConditions(edge.data.condition || []);
            console.log('✅ Edge editor drawer opened successfully!');
            this.showNotification(`🎯 Editing pathway: ${edge.data.label || 'Untitled'}`, 'info');
        }, 100);
    }

    // Bland AI-style saved state management
    markAsSaved() {
        this.isSaved = true;
        this.hasUnsavedChanges = false;
        this.updateSavedIndicator();
        console.log('Flowchart marked as saved (Bland AI approach)');
    }

    markAsUnsaved() {
        this.isSaved = false;
        this.hasUnsavedChanges = true;
        this.updateSavedIndicator();
        console.log('Flowchart marked as unsaved');
    }

    updateSavedIndicator() {
        const saveButton = document.getElementById('saveFlowchart');
        if (!saveButton) return;

        if (this.isSaved) {
            // Bland AI style - show "Saved" with checkmark
            saveButton.innerHTML = '<i class="fas fa-check"></i> Saved';
            saveButton.className = 'bg-green-600 text-white px-4 py-2 rounded-lg hover:bg-green-700 transition-colors';
            saveButton.disabled = false; // Keep enabled like Bland AI
        } else {
            // Show "Save Flowchart" when unsaved
            saveButton.innerHTML = '<i class="fas fa-save"></i> Save Flowchart';
            saveButton.className = 'bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors';
            saveButton.disabled = false;
        }
    }

    // Utility method to toggle the visibility of the variables panel
    toggleVariablesPanel(show) {
        const content = document.getElementById('extractVariablesContent');
        if (content) {
            content.classList.toggle('hidden', !show);
        }
    }

    // Placeholder for addVariable - actual implementation would create UI elements
    addVariable() {
        console.log('Adding variable placeholder');
        // This would typically involve creating and appending new input fields for variable name, type, etc.
    }

    // Placeholder for updateVariableCount
    updateVariableCount() {
        const count = document.querySelectorAll('#variablesList .variable-item').length;
        console.log('Variable count updated:', count);
        // Update UI element if one exists
    }

    // Placeholder for switchEdgeEditorTab
    switchEdgeEditorTab(tabId) {
        console.log('Switching to tab:', tabId);
        // Implement logic to show/hide tab content
    }

    // Placeholder for renderConditions
    renderConditions(conditions) {
        console.log('Rendering conditions:', conditions);
        // Implement logic to display existing conditions and allow adding new ones
        const container = document.getElementById('conditionsContainer');
        if (container) {
            container.innerHTML = ''; // Clear existing
            conditions.forEach((condition, index) => {
                // Recreate the condition UI elements and populate them
                // For now, just a placeholder log
                console.log(`Condition ${index}:`, condition);
                const conditionTemplate = document.getElementById('conditionTemplate');
                if (conditionTemplate) {
                    const clone = conditionTemplate.cloneNode(true);
                    clone.id = '';
                    clone.classList.remove('hidden');

                    // Populate fields based on condition data
                    const operatorSelect = clone.querySelector('.condition-operator-select');
                    const variableSelect = clone.querySelector('.condition-variable-select');
                    const valueInput = clone.querySelector('.condition-value-input');

                    if (operatorSelect) operatorSelect.value = condition.operator || 'equals';
                    if (variableSelect) {
                        // Populate variable dropdown dynamically
                        const availableVars = this.getAvailableVariables();
                        variableSelect.innerHTML = availableVars.map(v => `<option value="${v}">${v}</option>`).join('');
                        variableSelect.value = condition.variable || '';
                    }
                    if (valueInput) valueInput.value = condition.value || '';

                    this.setupConditionEventListeners(clone); // Ensure listeners are attached
                    container.appendChild(clone);
                }
            });
        }
    }

    // Placeholder for setupConditionEventListeners
    setupConditionEventListeners(conditionElement) {
        console.log('Setting up event listeners for a condition element');
        // Add listeners for remove button, operator change, variable change, value change
        const removeBtn = conditionElement.querySelector('.remove-condition-btn');
        if (removeBtn) {
            removeBtn.addEventListener('click', () => {
                conditionElement.remove();
                // Potentially update edge data here
            });
        }

        const operatorSelect = conditionElement.querySelector('.condition-operator-select');
        if (operatorSelect) {
            operatorSelect.addEventListener('change', () => {
                // Update edge data
            });
        }

        const variableSelect = conditionElement.querySelector('.condition-variable-select');
        if (variableSelect) {
            // Populate dropdown with available variables
            const availableVars = this.getAvailableVariables();
            variableSelect.innerHTML = availableVars.map(v => `<option value="${v}">${v}</option>`).join('');
            variableSelect.addEventListener('change', () => {
                // Update edge data
            });
        }

        const valueInput = conditionElement.querySelector('.condition-value-input');
        if (valueInput) {
            valueInput.addEventListener('input', () => {
                // Update edge data
            });
        }
    }

    // Placeholder for saveEdgeEditor
    saveEdgeEditor() {
        console.log('Saving edge editor changes...');
        const edgeId = this.currentEdgeEditing;
        const edge = this.edges.find(e => e.id === edgeId);
        if (!edge) return;

        // Get values from UI
        const edgeLabelInput = document.getElementById('edgeLabelInput');
        const edgeDescriptionInput = document.getElementById('edgeDescriptionInput');
        const alwaysPickToggle = document.getElementById('alwaysPickToggle');
        const conditionsContainer = document.getElementById('conditionsContainer');

        edge.data.label = edgeLabelInput?.value || '';
        edge.data.description = edgeDescriptionInput?.value || '';
        edge.data.alwaysPick = alwaysPickToggle?.checked || false;

        // Update conditions
        const newConditions = [];
        conditionsContainer.querySelectorAll('.condition-item').forEach(item => {
            const operatorSelect = item.querySelector('.condition-operator-select');
            const variableSelect = item.querySelector('.condition-variable-select');
            const valueInput = item.querySelector('.condition-value-input');

            if (operatorSelect && variableSelect && valueInput && variableSelect.value) {
                newConditions.push({
                    operator: operatorSelect.value,
                    variable: variableSelect.value,
                    value: valueInput.value
                });
            }
        });
        edge.data.condition = newConditions;

        this.renderAllEdges();
        this.markAsUnsaved();
        this.cancelEdgeEditor(); // Close the editor
        this.showNotification('Edge updated successfully!', 'success');
    }

    // Placeholder for cancelEdgeEditor
    cancelEdgeEditor() {
        console.log('Canceling edge editor...');
        this.currentEdgeEditing = null;
        const drawer = document.getElementById('edgeEditorDrawer');
        if (drawer) {
            drawer.classList.remove('show-drawer', 'translate-x-0');
            drawer.classList.add('translate-x-full');
            
            // Hide the drawer completely after animation
            setTimeout(() => {
                drawer.style.display = 'none';
            }, 300);
        }
    }

    hideAllActionButtons() {
        console.log('Hiding all action buttons...');
        // Hide any floating action buttons or toolbars that might conflict
        const actionButtons = document.querySelectorAll('.floating-action-buttons, .node-toolbar');
        actionButtons.forEach(btn => {
            if (btn.style) {
                btn.style.display = 'none';
            }
        });
    }

    switchEdgeEditorTab(tabName) {
        console.log('Switching to edge editor tab:', tabName);
        
        // Handle tab switching
        const pathwayTab = document.getElementById('pathwayLabelTab');
        const advancedTab = document.getElementById('advancedSettingsTab');
        const pathwayContent = document.getElementById('pathwayLabelContent');
        const advancedContent = document.getElementById('advancedSettingsContent');

        if (tabName === 'pathway') {
            if (pathwayTab) {
                pathwayTab.classList.add('text-white', 'bg-blue-600', 'border-b-2', 'border-blue-600');
                pathwayTab.classList.remove('text-gray-600', 'bg-gray-100');
            }
            if (advancedTab) {
                advancedTab.classList.add('text-gray-600', 'bg-gray-100');
                advancedTab.classList.remove('text-white', 'bg-blue-600', 'border-b-2', 'border-blue-600');
            }
            if (pathwayContent) pathwayContent.classList.remove('hidden');
            if (advancedContent) advancedContent.classList.add('hidden');
        } else if (tabName === 'advanced') {
            if (advancedTab) {
                advancedTab.classList.add('text-white', 'bg-blue-600', 'border-b-2', 'border-blue-600');
                advancedTab.classList.remove('text-gray-600', 'bg-gray-100');
            }
            if (pathwayTab) {
                pathwayTab.classList.add('text-gray-600', 'bg-gray-100');
                pathwayTab.classList.remove('text-white', 'bg-blue-600', 'border-b-2', 'border-blue-600');
            }
            if (advancedContent) advancedContent.classList.remove('hidden');
            if (pathwayContent) pathwayContent.classList.add('hidden');
        }
    }

    renderConditions(conditions = []) {
        console.log('Rendering conditions:', conditions);
        const conditionsContainer = document.getElementById('conditionsContainer');
        if (!conditionsContainer) {
            console.warn('Conditions container not found');
            return;
        }

        // Clear existing conditions
        conditionsContainer.innerHTML = '';

        // Render each condition
        conditions.forEach((condition, index) => {
            this.addConditionToUI(condition, index);
        });

        // If no conditions exist, show empty state
        if (conditions.length === 0) {
            const emptyState = document.createElement('div');
            emptyState.className = 'text-center text-gray-400 text-sm py-4';
            emptyState.textContent = 'No conditions added yet. Click "Add Condition" to get started.';
            conditionsContainer.appendChild(emptyState);
        }
    }

    addConditionToUI(condition = {}, index = 0) {
        const conditionsContainer = document.getElementById('conditionsContainer');
        const template = document.getElementById('conditionTemplate');
        
        if (!conditionsContainer || !template) {
            console.warn('Conditions container or template not found');
            return;
        }

        // Clone the template
        const conditionElement = template.firstElementChild.cloneNode(true);
        
        // Set up the condition data
        const operatorSelect = conditionElement.querySelector('.condition-operator-select');
        const variableSelect = conditionElement.querySelector('.condition-variable-select');
        const valueInput = conditionElement.querySelector('.condition-value-input');
        const logicSelect = conditionElement.querySelector('.condition-logic-select');

        if (operatorSelect) operatorSelect.value = condition.operator || 'equals';
        if (variableSelect) variableSelect.value = condition.variable || '';
        if (valueInput) valueInput.value = condition.value || '';
        if (logicSelect) logicSelect.value = condition.logic || 'AND';

        // Add delete handler
        const deleteBtn = conditionElement.querySelector('.delete-condition-btn');
        if (deleteBtn) {
            deleteBtn.addEventListener('click', () => {
                conditionElement.remove();
                // Re-render to update empty state if needed
                const remaining = conditionsContainer.querySelectorAll('.condition-item');
                if (remaining.length === 0) {
                    this.renderConditions([]);
                }
            });
        }

        conditionsContainer.appendChild(conditionElement);
    }
}

// Initialize flowchart builder when DOM is loaded
let flowchartBuilder;

document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM loaded, initializing FlowchartBuilder...');
    window.flowchartBuilder = new FlowchartBuilder();
});