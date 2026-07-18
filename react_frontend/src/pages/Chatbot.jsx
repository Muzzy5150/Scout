import React, { useState, useRef, useEffect } from 'react';
import DashboardLayout from "../components/DashboardLayout";

const CHATBOT_API_URL = '/api/chatbot';

const Chatbot = () => {
    // Get user data for user-specific storage
    const [user] = useState(() => {
        const userData = localStorage.getItem('user');
        return userData ? JSON.parse(userData) : null;
    });

    const userId = user?.id || 'guest';

    // Dummy history data
    const dummyHistory = [
        { id: '1', title: 'MacBook Air under $700', date: '2 hours ago', active: true },
        { id: '2', title: 'Reliable cars under $20k', date: 'Yesterday', active: false },
        { id: '3', title: 'Sony mirrorless cameras', date: 'March 10', active: false },
        { id: '4', title: 'Office furniture nearby', date: 'March 8', active: false },
        { id: '5', title: 'Cordless tool bundles', date: 'March 5', active: false },
    ];

    const [messages, setMessages] = useState(() => {
        // User-specific localStorage key
        const saved = localStorage.getItem(`chatbot_messages_${userId}`);
        return saved ? JSON.parse(saved) : [
            { id: 1, text: "Hello! I'm Scout, your AI marketplace agent. Try 'M2 MacBook Air under $700' or 'Honda Civic under $15,000'.", sender: 'bot', time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) },
        ];
    });
    const [inputValue, setInputValue] = useState(() => {
        const initialQuery = sessionStorage.getItem('scout_initial_query') || '';
        sessionStorage.removeItem('scout_initial_query');
        return initialQuery;
    });
    const [sessionId, setSessionId] = useState(() => {
        return localStorage.getItem(`chatbot_session_id_${userId}`);
    });
    const [isLoading, setIsLoading] = useState(false);
    const [showResetModal, setShowResetModal] = useState(false);
    const [outreachDrafts, setOutreachDrafts] = useState({});
    const scrollContainerRef = useRef(null);
    const eventSourceRef = useRef(null); // Track EventSource for cleanup

    const scrollToBottom = () => {
        if (scrollContainerRef.current) {
            scrollContainerRef.current.scrollTop = scrollContainerRef.current.scrollHeight;
        }
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages]);

    // Poll for new messages while search is in progress
    useEffect(() => {
        if (!isLoading || !sessionId || userId === 'guest') {
            return; // Don't poll if not searching or no session
        }

        console.log('[CHATBOT-POLL] Starting message polling...');
        const pollStartTime = Date.now();
        const MAX_POLL_DURATION = 5 * 60 * 1000; // 5 minutes safety timeout

        const pollInterval = setInterval(async () => {
            // Safety timeout: stop polling after 5 minutes
            if (Date.now() - pollStartTime > MAX_POLL_DURATION) {
                console.log('[CHATBOT-POLL] Safety timeout reached, stopping polling');
                setIsLoading(false);
                return;
            }

            try {
                const response = await fetch(`${CHATBOT_API_URL}/messages?session_id=${sessionId}&user_id=${userId}`);
                if (response.ok) {
                    const data = await response.json();

                    // If backend says search is no longer running, stop polling
                    if (!data.should_show_loading) {
                        console.log('[CHATBOT-POLL] Backend indicates search is done, stopping polling');
                        // Still update messages in case there are new ones
                        if (data.messages && data.messages.length > 0) {
                            const newMessages = data.messages.map((msg, idx) => ({
                                id: msg._id || idx,
                                text: msg.content,
                                sender: msg.role === 'user' ? 'user' : 'bot',
                                time: new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
                                metadata: msg.metadata
                            }));
                            setMessages(newMessages);
                        }
                        setIsLoading(false);
                        return;
                    }

                    // Check if there are new messages
                    if (data.messages && data.messages.length > messages.length) {
                        console.log('[CHATBOT-POLL] New messages detected:', data.messages.length - messages.length);

                        // Convert MongoDB messages to frontend format
                        const newMessages = data.messages.map((msg, idx) => ({
                            id: msg._id || idx,
                            text: msg.content,
                            sender: msg.role === 'user' ? 'user' : 'bot',
                            time: new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
                            metadata: msg.metadata
                        }));

                        setMessages(newMessages);
                    }
                }
            } catch (error) {
                console.error('[CHATBOT-POLL] Error polling messages:', error);
            }
        }, 3000); // Poll every 3 seconds

        return () => {
            console.log('[CHATBOT-POLL] Stopping message polling');
            clearInterval(pollInterval);
        };
    }, [isLoading, sessionId, userId, messages.length]);

    // Cleanup EventSource on unmount or when navigating away
    useEffect(() => {
        // On mount, load messages from MongoDB if session exists
        const loadMessagesFromDB = async () => {
            if (sessionId && userId && userId !== 'guest') {
                try {
                    console.log('[CHATBOT-DB] Loading messages from MongoDB...');
                    const response = await fetch(`${CHATBOT_API_URL}/messages?session_id=${sessionId}&user_id=${userId}`);

                    if (response.ok) {
                        const data = await response.json();
                        console.log('[CHATBOT-DB] Loaded messages:', data.count);

                        if (data.messages && data.messages.length > 0) {
                            // Convert backend messages to frontend format
                            const frontendMessages = data.messages.map((msg, index) => ({
                                id: msg.id || index,
                                text: msg.content,
                                sender: msg.role === 'user' ? 'user' : 'bot',
                                time: msg.timestamp ? new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '',
                                metadata: msg.metadata
                            }));

                            setMessages(frontendMessages);

                            // Check if we should show loading (search in progress)
                            if (data.should_show_loading) {
                                console.log('[CHATBOT-DB] Search still in progress, enabling polling...');
                                setIsLoading(true);
                                // Polling will handle loading new messages automatically
                                // No need to reconnect to EventSource - polling is sufficient
                            }
                        }
                    }
                } catch (error) {
                    console.error('[CHATBOT-DB] Error loading messages:', error);
                }
            }
        };

        loadMessagesFromDB();

        // Cleanup EventSource on unmount
        return () => {
            if (eventSourceRef.current) {
                console.log('[CHATBOT-SSE] Cleaning up EventSource on unmount');
                eventSourceRef.current.close();
                eventSourceRef.current = null;
            }
        };
    }, [sessionId, userId]);

    // Persist messages and session ID with user-specific keys
    useEffect(() => {
        // Save ALL messages (including temporary ones) so they persist across navigation
        // Limit to 30 messages
        const messagesToSave = messages.slice(-30);
        localStorage.setItem(`chatbot_messages_${userId}`, JSON.stringify(messagesToSave));

        if (sessionId) {
            localStorage.setItem(`chatbot_session_id_${userId}`, sessionId);
        } else {
            localStorage.removeItem(`chatbot_session_id_${userId}`);
        }
    }, [messages, sessionId, userId]);

    const sendMessageToAPI = async (userMessage, instantAckId = null) => {
        // ========================= START: SSE STREAMING IMPLEMENTATION =========================
        console.log('[CHATBOT-SSE] ===== Starting SSE streaming request =====');
        console.log('[CHATBOT-SSE] Message:', userMessage);

        try {
            setIsLoading(true);

            // Close any existing EventSource before starting new one
            if (eventSourceRef.current) {
                console.log('[CHATBOT-SSE] Closing existing EventSource');
                eventSourceRef.current.close();
                eventSourceRef.current = null;
            }

            console.log('[CHATBOT-SSE] User ID:', user?.id);
            console.log('[CHATBOT-SSE] Session ID:', sessionId);

            // Build query parameters for EventSource (GET-style)
            const params = new URLSearchParams({
                message: userMessage,
                session_id: sessionId || '',
                user_id: user?.id || ''
            });

            const sseUrl = `${CHATBOT_API_URL}/message?${params.toString()}`;
            console.log('[CHATBOT-SSE] Connecting to:', sseUrl);

            const eventSource = new EventSource(sseUrl);
            eventSourceRef.current = eventSource; // Store reference for cleanup
            let receivedMessages = [];
            let eventCount = 0;

            eventSource.onopen = () => {
                console.log('[CHATBOT-SSE] ✅ Connection opened successfully');
            };

            eventSource.onmessage = (event) => {
                eventCount++;
                console.log(`[CHATBOT-SSE] Event #${eventCount} received`);

                try {
                    const data = JSON.parse(event.data);
                    console.log('[CHATBOT-SSE] Event type:', data.type);
                    console.log('[CHATBOT-SSE] Event data:', data);

                    // Update session ID if provided
                    if (data.session_id && !sessionId) {
                        console.log('[CHATBOT-SSE] New session ID:', data.session_id);
                        setSessionId(data.session_id);
                    }

                    // Remove instant_ack if backend says it's not needed
                    if (instantAckId && data.type !== 'acknowledgment') {
                        console.log('[CHATBOT-SSE] Removing frontend instant_ack');
                        setMessages(prev => prev.filter(msg => msg.id !== instantAckId));
                    }

                    if (data.type === 'acknowledgment') {
                        // Backend sent acknowledgment, replace frontend one
                        console.log('[CHATBOT-SSE] Acknowledgment from backend:', data.message);
                        if (instantAckId) {
                            setMessages(prev => prev.map(msg =>
                                msg.id === instantAckId
                                    ? { ...msg, text: data.message, metadata: { type: 'acknowledgment' } }
                                    : msg
                            ));
                        } else {
                            setMessages(prev => [...prev, {
                                id: Date.now(),
                                text: data.message,
                                sender: 'bot',
                                time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
                                metadata: { type: 'acknowledgment' }
                            }]);
                        }

                    } else if (data.type === 'status') {
                        // Status update (e.g., "Searching Los Angeles...")
                        console.log('[CHATBOT-SSE] Status update:', data.message);
                        const statusMsg = {
                            id: Date.now() + Math.random(),
                            text: data.message,
                            sender: 'bot',
                            time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
                            metadata: { type: 'status', region: data.region }
                        };
                        setMessages(prev => [...prev, statusMsg]);
                        receivedMessages.push(statusMsg);

                    } else if (data.type === 'listing') {
                        // Individual car listing received!
                        console.log('[CHATBOT-SSE] *** LISTING RECEIVED ***:', data.data?.title || 'Unknown');
                        console.log('[CHATBOT-SSE] Listing count:', data.count);

                        const listingMsg = {
                            id: Date.now() + Math.random(),
                            text: data.message || formatListingMessage(data.data, data.count),
                            sender: 'bot',
                            time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
                            metadata: {
                                type: 'listing',
                                data: data.data,
                                count: data.count,
                                region: data.region
                            }
                        };
                        setMessages(prev => [...prev, listingMsg]);
                        receivedMessages.push(listingMsg);

                    } else if (data.type === 'complete') {
                        // Search complete
                        console.log('[CHATBOT-SSE] ===== SEARCH COMPLETE ===== Total:', data.total);

                        // Remove temporary acknowledgment messages now that real results are here
                        setMessages(prev => prev.filter(msg => !msg.metadata?.temporary));

                        if (data.message) {
                            const completeMsg = {
                                id: Date.now() + Math.random(),
                                text: data.message,
                                sender: 'bot',
                                time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
                                metadata: { type: 'complete', total: data.total }
                            };
                            setMessages(prev => [...prev, completeMsg]);
                            receivedMessages.push(completeMsg);
                        }

                        // Close connection
                        console.log('[CHATBOT-SSE] Closing EventSource connection');
                        eventSource.close();
                        eventSourceRef.current = null;
                        setIsLoading(false);

                    } else if (data.type === 'error') {
                        // Error occurred
                        console.error('[CHATBOT-SSE] Error event:', data.message);
                        const errorMsg = {
                            id: Date.now(),
                            text: `❌ Error: ${data.message}`,
                            sender: 'bot',
                            time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
                            metadata: { type: 'error' }
                        };
                        setMessages(prev => [...prev, errorMsg]);
                        eventSource.close();
                        setIsLoading(false);

                    } else if (data.type === 'response') {
                        // ===== Generic response (greeting, question, etc.) =====
                        console.log('[CHATBOT-SSE] Generic response received:', data.response);

                        // Remove temporary messages when receiving final response
                        setMessages(prev => prev.filter(msg => !msg.metadata?.temporary));

                        setMessages(prev => [...prev, {
                            id: Date.now(),
                            text: data.response,
                            sender: 'bot',
                            time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
                            metadata: { type: 'response', status: data.status }
                        }]);
                        eventSource.close();
                        eventSourceRef.current = null;
                        setIsLoading(false);

                    } else {
                        // Generic response
                        console.log('[CHATBOT-SSE] Generic response:', data.response);

                        if (data.response) {
                            setMessages(prev => [...prev, {
                                id: Date.now(),
                                text: data.response,
                                sender: 'bot',
                                time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-minute' })
                            }]);
                        }
                        eventSource.close();
                        eventSourceRef.current = null;
                        setIsLoading(false);
                    }

                } catch (parseError) {
                    console.error('[CHATBOT-SSE] Error parsing event data:', parseError);
                    console.error('[CHATBOT-SSE] Raw event data:', event.data);
                }
            };

            eventSource.onerror = (error) => {
                console.error('[CHATBOT-SSE] ❌ EventSource error:', error);
                console.log('[CHATBOT-SSE] ReadyState:', eventSource.readyState);

                eventSource.close();
                eventSourceRef.current = null;
                setIsLoading(false);

                // Remove temporary messages on error
                setMessages(prev => prev.filter(msg => !msg.metadata?.temporary));

                // Show error message if no messages were received
                if (receivedMessages.length === 0) {
                    const errorMessage = {
                        id: Date.now(),
                        text: `Scout is offline. Start the project with “npm run dev” from the workspace root, then try again.`,
                        sender: 'bot',
                        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                    };
                    setMessages(prev => [...prev, errorMessage]);
                }
            };

        } catch (error) {
            console.error('[CHATBOT-SSE] Fatal error:', error);
            setIsLoading(false);
            eventSourceRef.current = null; // Clear reference on error

            const errorMessage = {
                id: Date.now(),
                text: `❌ Error: ${error.message}`,
                sender: 'bot',
                time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
            };
            setMessages(prev => [...prev, errorMessage]);
        }
        // ========================= END: SSE STREAMING IMPLEMENTATION =========================
    };

    // ========================= START: LISTING MESSAGE FORMATTER =========================
    const formatListingMessage = (listing, count) => {
        console.log('[CHATBOT-SSE] Formatting listing for display');
        if (!listing) return `🚗 Listing #${count}`;

        const title = listing.title || 'Unknown Car';
        const price = listing.price || 'N/A';
        const miles = listing.odometer_miles || listing.odometer || '';
        const region = listing._region_name || listing.State || '';

        return `🚗 **Listing #${count}**: ${title}\n💰 Price: ${price}${miles ? `\n🛣️ Miles: ${miles}` : ''}${region ? `\n📍 Location: ${region}` : ''}`;
    };
    // ========================= END: LISTING MESSAGE FORMATTER =========================

    const handleNewChat = () => {
        setShowResetModal(true);
    };

    const confirmNewChat = async () => {
        // Delete session from backend
        if (sessionId && user?.id) {
            try {
                await fetch(`${CHATBOT_API_URL}/session/${sessionId}?user_id=${user.id}`, {
                    method: 'DELETE'
                });
                console.log('[CHATBOT] Session deleted from backend:', sessionId);
            } catch (error) {
                console.error('[CHATBOT] Error deleting session from backend:', error);
            }
        }

        const welcomeMessage = {
            id: 1,
            text: "Hello! I'm Scout, your AI marketplace agent. Try 'M2 MacBook Air under $700' or 'Honda Civic under $15,000'.",
            sender: 'bot',
            time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        };
        setMessages([welcomeMessage]);
        setSessionId(null);

        // Clear user-specific localStorage
        localStorage.removeItem(`chatbot_messages_${userId}`);
        localStorage.removeItem(`chatbot_session_id_${userId}`);

        // Close any active EventSource
        if (eventSourceRef.current) {
            eventSourceRef.current.close();
            eventSourceRef.current = null;
        }
        setIsLoading(false);
        setShowResetModal(false);
    };

    const addBotMessage = (text, metadata = {}) => {
        setMessages(prev => [...prev, {
            id: Date.now() + Math.random(),
            text,
            sender: 'bot',
            time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
            metadata
        }]);
    };

    const draftSellerMessage = async (listing, count) => {
        const draftKey = String(count);
        setOutreachDrafts(prev => ({
            ...prev,
            [draftKey]: { ...(prev[draftKey] || {}), status: 'drafting', error: null }
        }));

        try {
            const response = await fetch(`${CHATBOT_API_URL}/seller-outreach/prepare`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: sessionId,
                    user_id: user?.id || userId,
                    listing,
                    channels: ['sms', 'email'],
                    message: `Hi, is this still available? I'm interested in ${listing.title || 'your listing'}.`
                })
            });
            const data = await response.json();
            if (!response.ok) throw new Error(data.message || 'Could not draft seller message');

            setOutreachDrafts(prev => ({
                ...prev,
                [draftKey]: {
                    status: 'draft',
                    conversationId: data.conversation_id,
                    message: data.message,
                    channels: data.channels || [],
                    error: null
                }
            }));
        } catch (error) {
            const errorText = error instanceof Error ? error.message : 'Could not draft seller message';
            setOutreachDrafts(prev => ({
                ...prev,
                [draftKey]: { ...(prev[draftKey] || {}), status: 'error', error: errorText }
            }));
            addBotMessage(`Seller outreach is not ready yet: ${errorText}`, { type: 'error' });
        }
    };

    const sendApprovedSellerMessage = async (count) => {
        const draftKey = String(count);
        const draft = outreachDrafts[draftKey];
        if (!draft?.conversationId) return;

        setOutreachDrafts(prev => ({
            ...prev,
            [draftKey]: { ...draft, status: 'sending', error: null }
        }));

        try {
            const response = await fetch(`${CHATBOT_API_URL}/seller-outreach/${draft.conversationId}/send`, {
                method: 'POST'
            });
            const data = await response.json();
            if (!response.ok) throw new Error(data.message || 'Could not send seller message');

            setOutreachDrafts(prev => ({
                ...prev,
                [draftKey]: { ...draft, status: 'sent', sentCount: data.sent_count, error: null }
            }));
            addBotMessage('✅ Seller message sent. I will notify you by text/email when the seller replies.', { type: 'seller_outreach_sent' });
        } catch (error) {
            const errorText = error instanceof Error ? error.message : 'Could not send seller message';
            setOutreachDrafts(prev => ({
                ...prev,
                [draftKey]: { ...draft, status: 'error', error: errorText }
            }));
            addBotMessage(`Could not send seller message: ${errorText}`, { type: 'error' });
        }
    };

    const handleSend = async (e) => {
        e.preventDefault();
        if (!inputValue.trim() || isLoading) return;

        const newMessage = {
            id: messages.length + 1,
            text: inputValue,
            sender: 'user',
            time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        };

        const userMessageText = inputValue;
        setMessages([...messages, newMessage]);
        setInputValue('');

        // Detect whether this looks like a marketplace search query.
        const isNumberSelection = /^\d+$/.test(userMessageText.trim()) ||
            /\b(first|second|third|one|two|three|1st|2nd|3rd)\b/i.test(userMessageText);

        const looksLikeMarketplaceQuery = !isNumberSelection && (
            /\b(want|need|looking for|find|search|show me|get me)\b/i.test(userMessageText) ||
            /\b(car|vehicle|laptop|computer|camera|phone|furniture|chair|desk|tool|guitar|collectible|honda|toyota|ford|apple|macbook|sony|canon|dewalt)\b/i.test(userMessageText) ||
            /\b(20\d{2}|19\d{2})\b/.test(userMessageText) || // Year pattern
            /\$\d+|under|budget|price/i.test(userMessageText) // Price pattern
        );

        let instantAckId = null;
        if (looksLikeMarketplaceQuery) {
            // Show instant acknowledgment immediately for potential car queries
            instantAckId = Date.now();
            const ackMessage = {
                id: instantAckId,
                text: "👍 *Got it!*\n\nSearching for suitable marketplace listings. I'll let you know shortly!",
                sender: 'bot',
                time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
                metadata: { type: 'instant_acknowledgment', temporary: true }
            };
            setMessages(prev => [...prev, ackMessage]);
            console.log('[CHATBOT] Showing instant acknowledgment (frontend)');
        }

        // Send to API
        await sendMessageToAPI(userMessageText, instantAckId);
    };

    return (
        <DashboardLayout>
            <div className="mx-auto flex h-[calc(100vh-120px)] max-w-[1500px] overflow-hidden rounded-[2rem] border border-black/10 bg-white/55 shadow-[0_24px_80px_rgba(20,24,15,.10)] animate-fade-in">

                {/* History Sidebar - Soft UI Left Panel */}
                <div className="hidden w-72 flex-col border-r border-black/10 bg-[#ecebe4] lg:flex">
                    <div className="border-b border-black/10 p-4">
                        <button
                            onClick={handleNewChat}
                            className="flex w-full items-center justify-center gap-2 rounded-2xl bg-[#171915] py-3 text-[11px] font-black text-white transition hover:-translate-y-0.5"
                        >
                            <i className="fas fa-plus text-[10px]"></i>
                            <span>New Conversation</span>
                        </button>
                    </div>

                    <div className="flex-1 overflow-y-auto p-3 space-y-1 custom-scrollbar">
                        <p className="px-3 py-2 text-[9px] font-black uppercase tracking-[.18em] text-black/35">Recent searches</p>
                        {dummyHistory.map((item) => (
                            <button
                                key={item.id}
                                className={`w-full text-left px-4 py-3 rounded-xl transition-all border group relative ${item.active
                                    ? 'bg-[#d8ff55] border-black/5 text-black'
                                    : 'bg-transparent border-transparent text-black/55 hover:bg-white/70 hover:border-black/5'
                                    }`}
                            >
                                <div className="flex flex-col">
                                    <span className="truncate pr-6 text-[12px] font-black">
                                        {item.title}
                                    </span>
                                    <span className="text-[10px] text-gray-400 mt-1 font-medium">{item.date}</span>
                                </div>
                                <i className={`fas fa-chevron-right absolute right-4 top-1/2 -translate-y-1/2 text-[9px] transition-all ${item.active ? 'text-primary-400 opacity-100' : 'text-gray-300 opacity-0 group-hover:opacity-100'
                                    }`}></i>
                            </button>
                        ))}

                        <div className="mt-6">
                            <p className="text-[9px] text-gray-400 font-black uppercase tracking-widest px-3 py-2">Older</p>
                            <button className="w-full text-left px-4 py-2.5 rounded-xl text-gray-500 hover:bg-white hover:text-gray-700 transition-all text-[11px] font-bold flex items-center space-x-2">
                                <i className="fas fa-history text-[10px]"></i>
                                <span>Load More History</span>
                            </button>
                        </div>
                    </div>

                    <div className="border-t border-black/10 p-4">
                        <div className="flex items-center space-x-3 px-2">
                            <div className="grid h-8 w-8 place-items-center rounded-full bg-[#171915] text-[10px] text-[#d8ff55]">
                                S
                            </div>
                            <div className="flex flex-col">
                                <span className="text-[11px] font-bold text-dark-900 truncate max-w-[120px]">
                                    {user?.username || 'Guest User'}
                                </span>
                                <span className="text-[9px] font-bold uppercase tracking-wider text-black/35">Marketplace search</span>
                            </div>
                        </div>
                    </div>
                </div>

                {/* Main Chat Container */}
                <div className="flex min-w-0 flex-1 flex-col bg-[#faf9f4]">
                    {/* Minimalistic Header */}
                    <div className="flex items-center justify-between border-b border-black/10 bg-[#faf9f4]/90 p-4 backdrop-blur-md sm:px-6">
                        <div className="flex items-center space-x-3">
                            <div className="lg:hidden w-8 h-8 bg-slate-50 rounded-lg flex items-center justify-center text-gray-400 border border-gray-100 mr-1">
                                <i className="fas fa-bars text-sm"></i>
                            </div>
                            <div className="relative grid h-11 w-11 place-items-center rounded-full bg-[#171915] font-black text-[#d8ff55]">
                                S
                                <span className="absolute bottom-0 right-0 h-3 w-3 rounded-full border-2 border-[#faf9f4] bg-green-500"></span>
                            </div>
                            <div>
                                <h2 className="text-lg font-black leading-none tracking-[-.03em]">Scout search</h2>
                                <p className="mt-1 flex items-center text-[9px] font-black uppercase tracking-[.16em] text-black/35">
                                    AI marketplace agent · online
                                </p>
                            </div>
                        </div>
                        <div className="flex items-center space-x-2">
                            <button
                                onClick={handleNewChat}
                                disabled={isLoading}
                                className={`flex items-center space-x-2 px-3 py-1.5 rounded-lg transition-all border font-bold text-[10px] ${isLoading
                                    ? 'bg-black/5 text-black/30 cursor-not-allowed border-black/5 opacity-60'
                                    : 'bg-white text-black hover:bg-[#d8ff55] border-black/10'
                                    }`}
                            >
                                <i className="fas fa-plus"></i>
                                <span className="hidden sm:inline">New Chat</span>
                            </button>
                        </div>
                    </div>

                    {/* Messages Area - Light & Clean */}
                    <div ref={scrollContainerRef} className="flex-1 space-y-6 overflow-y-auto p-4 scroll-smooth sm:p-7">
                        {messages.map((msg) => (
                            <div key={msg.id} className={`flex ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
                                <div className={`flex max-w-[85%] ${msg.sender === 'user' ? 'flex-row-reverse' : 'flex-row'} items-end`}>
                                    <div className={`grid h-8 w-8 flex-shrink-0 place-items-center rounded-full text-[9px] font-black ${msg.sender === 'user' ? 'ml-2 bg-[#d8ff55] text-black' : 'mr-2 bg-[#171915] text-[#d8ff55]'}`}>
                                        {msg.sender === 'user' ? 'YOU' : 'S'}
                                    </div>

                                    {/* ========== FANCY LISTING CARD ========== */}
                                    {msg.metadata?.type === 'listing' && msg.metadata?.data ? (
                                        <div className="w-full max-w-md overflow-hidden rounded-[1.5rem] border border-black/10 bg-white shadow-[0_12px_40px_rgba(20,24,15,.08)] transition duration-300 hover:-translate-y-0.5 animate-fade-in">
                                            {/* Header Badge */}
                                            <div className="flex items-center justify-between border-b border-black/10 bg-[#ecebe4] px-4 py-3">
                                                <div className="flex items-center space-x-2">
                                                    <span className="grid h-6 w-6 place-items-center rounded-full bg-[#171915] text-[9px] font-black text-[#d8ff55]">{msg.metadata.count}</span>
                                                    <span className="text-xs font-black">Marketplace match</span>
                                                </div>
                                                {msg.metadata.region && (
                                                    <span className="text-[9px] text-gray-500 bg-white border border-gray-100 px-2 py-0.5 rounded-full font-bold uppercase tracking-wider">
                                                        📍 {msg.metadata.region}
                                                    </span>
                                                )}
                                            </div>

                                            {/* Car Details */}
                                            <div className="p-4">
                                                {/* Title */}
                                                <h3 className="text-sm font-bold text-dark-900 mb-2 line-clamp-1 font-display">
                                                    {msg.metadata.data.title ||
                                                        `${msg.metadata.data.model_year || ''} ${msg.metadata.data.make || ''} ${msg.metadata.data.model_name || ''}`.trim() ||
                                                        'Marketplace listing'}
                                                </h3>

                                                {/* Price Tag */}
                                                {msg.metadata.data.price && (
                                                    <div className="mb-3">
                                                        <div className="inline-flex items-center space-x-1.5 bg-slate-50 border border-slate-100 rounded-lg px-3 py-1.5">
                                                            <span className="text-xl font-black tracking-[-.03em]">{msg.metadata.data.price}</span>
                                                        </div>
                                                    </div>
                                                )}

                                                {/* Key Details Grid */}
                                                <div className="grid grid-cols-2 gap-2 mb-3">
                                                    {msg.metadata.data.odometer_miles && (
                                                        <div className="flex items-center space-x-2 bg-slate-50/50 rounded-lg px-2.5 py-1.5 border border-slate-100/50">
                                                            <i className="fas fa-tachometer-alt text-gray-400 text-[10px]"></i>
                                                            <div>
                                                                <p className="text-[8px] text-gray-400 uppercase font-black tracking-tighter">Mileage</p>
                                                                <p className="text-[11px] font-bold text-dark-800">
                                                                    {typeof msg.metadata.data.odometer_miles === 'number'
                                                                        ? msg.metadata.data.odometer_miles.toLocaleString()
                                                                        : msg.metadata.data.odometer_miles} mi
                                                                </p>
                                                            </div>
                                                        </div>
                                                    )}

                                                    {msg.metadata.data.model_year && (
                                                        <div className="flex items-center space-x-2 bg-slate-50/50 rounded-lg px-2.5 py-1.5 border border-slate-100/50">
                                                            <i className="fas fa-calendar text-gray-400 text-[10px]"></i>
                                                            <div>
                                                                <p className="text-[8px] text-gray-400 uppercase font-black tracking-tighter">Year</p>
                                                                <p className="text-[11px] font-bold text-dark-800">{msg.metadata.data.model_year}</p>
                                                            </div>
                                                        </div>
                                                    )}
                                                </div>

                                                {/* VIN */}
                                                {msg.metadata.data.vin && (
                                                    <div className="mb-3 bg-slate-50 border border-slate-100 rounded-lg px-2.5 py-1.5">
                                                        <p className="text-[8px] text-gray-400 uppercase font-black tracking-tighter mb-0.5">VIN</p>
                                                        <p className="text-[10px] font-mono text-dark-700 font-bold">{msg.metadata.data.vin}</p>
                                                    </div>
                                                )}

                                                {/* Action Buttons */}
                                                <div className="space-y-2">
                                                    {(msg.metadata.data.source_url || msg.metadata.data.url) && (
                                                        <a href={msg.metadata.data.source_url || msg.metadata.data.url}
                                                            target="_blank"
                                                            rel="noopener noreferrer"
                                                            className="block w-full rounded-xl bg-[#171915] py-3 text-center text-[11px] font-black text-white transition hover:bg-black active:scale-95">
                                                            <i className="fas fa-external-link-alt mr-1.5"></i>
                                                            View Details
                                                        </a>
                                                    )}

                                                    <button
                                                        type="button"
                                                        onClick={() => draftSellerMessage(msg.metadata.data, msg.metadata.count)}
                                                        disabled={['drafting', 'sending', 'sent'].includes(outreachDrafts[String(msg.metadata.count)]?.status)}
                                                        className="block w-full rounded-xl bg-[#d8ff55] py-3 text-center text-[11px] font-black text-black transition hover:bg-[#c6f13d] active:scale-95 disabled:cursor-not-allowed disabled:opacity-60">
                                                        <i className="fas fa-envelope mr-1.5"></i>
                                                        {outreachDrafts[String(msg.metadata.count)]?.status === 'drafting' ? 'Drafting message…' : 'Contact seller'}
                                                    </button>
                                                </div>

                                                {outreachDrafts[String(msg.metadata.count)]?.status === 'draft' && (
                                                    <div className="mt-3 rounded-2xl border border-black/10 bg-[#faf9f4] p-3">
                                                        <p className="mb-2 text-[9px] font-black uppercase tracking-[.16em] text-black/35">Review before sending</p>
                                                        <p className="whitespace-pre-line text-[11px] font-medium leading-relaxed text-black/75">{outreachDrafts[String(msg.metadata.count)].message}</p>
                                                        <button
                                                            type="button"
                                                            onClick={() => sendApprovedSellerMessage(msg.metadata.count)}
                                                            className="mt-3 block w-full rounded-xl bg-[#171915] py-3 text-center text-[11px] font-black text-white transition hover:bg-black active:scale-95">
                                                            Approve & send seller message
                                                        </button>
                                                    </div>
                                                )}

                                                {outreachDrafts[String(msg.metadata.count)]?.status === 'sending' && (
                                                    <div className="mt-3 rounded-2xl border border-black/10 bg-[#faf9f4] p-3 text-[11px] font-bold text-black/60">
                                                        Sending approved message…
                                                    </div>
                                                )}

                                                {outreachDrafts[String(msg.metadata.count)]?.status === 'sent' && (
                                                    <div className="mt-3 rounded-2xl border border-green-200 bg-green-50 p-3 text-[11px] font-bold text-green-700">
                                                        Sent. You’ll be notified when the seller replies.
                                                    </div>
                                                )}

                                                {outreachDrafts[String(msg.metadata.count)]?.status === 'error' && (
                                                    <div className="mt-3 rounded-2xl border border-red-200 bg-red-50 p-3 text-[11px] font-bold text-red-700">
                                                        {outreachDrafts[String(msg.metadata.count)]?.error}
                                                    </div>
                                                )}
                                            </div>

                                            {/* Footer Tip */}
                                            <div className="bg-slate-50/50 px-4 py-2 border-t border-gray-100">
                                                <p className="text-[9px] text-gray-400 text-center font-bold">
                                                    Type <span className="font-black text-black">{msg.metadata.count}</span> to select this item and contact the seller
                                                </p>
                                            </div>
                                        </div>
                                    ) : (
                                        /* ========== REGULAR MESSAGE BUBBLE ========== */
                                        <div className={`relative px-5 py-3 rounded-2xl shadow-soft border ${msg.sender === 'user'
                                            ? 'bg-[#171915] text-white border-black rounded-br-md'
                                            : 'bg-white text-[#171915] border-black/10 rounded-bl-md'}`}>
                                            <p className="text-[13px] font-medium leading-relaxed whitespace-pre-line">{msg.text}</p>

                                            {/* Display car results if available (old format for non-listing messages) */}
                                            {msg.metadata?.results && msg.metadata.results.length > 0 && (
                                                <div className="mt-3 space-y-2 border-t border-gray-100 pt-3">
                                                    {msg.metadata.results.slice(0, 3).map((car, idx) => (
                                                        <div key={idx} className="bg-slate-50 rounded-xl p-3 border border-slate-100 hover:shadow-sm transition-all">
                                                            <div className="flex justify-between items-start mb-1">
                                                                <h4 className="font-bold text-[11px] text-dark-900 line-clamp-1">{car.title || 'Car Listing'}</h4>
                                                                <span className="text-[11px] font-bold text-primary-600">{car.price || 'N/A'}</span>
                                                            </div>
                                                            <div className="grid grid-cols-2 gap-1 text-[9px] text-gray-500 font-bold uppercase tracking-tighter">
                                                                {car.model_year && <span>{car.model_year} • {car.make}</span>}
                                                                {car.odometer_miles && <span className="text-right">{car.odometer_miles.toLocaleString()} mi</span>}
                                                            </div>
                                                            {car.url && (
                                                                <a href={car.url} target="_blank" rel="noopener noreferrer"
                                                                    className="inline-block mt-2 text-[10px] text-primary-600 hover:text-primary-700 font-bold">
                                                                    View →
                                                                </a>
                                                            )}
                                                        </div>
                                                    ))}
                                                </div>
                                            )}

                                            <span className={`text-[8px] mt-1.5 block opacity-50 font-black uppercase tracking-widest ${msg.sender === 'user' ? 'text-white' : 'text-gray-400'}`}>
                                                {msg.time}
                                            </span>
                                        </div>
                                    )}
                                </div>
                            </div>
                        ))}


                        {/* Loading indicator */}
                        {isLoading && (
                            <div className="flex justify-start">
                                <div className="flex items-end">
                                    <div className="flex-shrink-0 w-7 h-7 rounded-lg flex items-center justify-center text-white text-[9px] bg-dark-900 mr-2">
                                        <i className="fas fa-robot"></i>
                                    </div>
                                    <div className="relative px-5 py-3 rounded-2xl shadow-soft border bg-white text-dark-900 border-gray-100 rounded-bl-none">
                                        <div className="flex space-x-1.5">
                                            <div className="w-1.5 h-1.5 bg-primary-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></div>
                                            <div className="w-1.5 h-1.5 bg-primary-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></div>
                                            <div className="w-1.5 h-1.5 bg-primary-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        )}
                    </div>

                    {/* Input Area - Minimalistic */}
                    <div className="border-t border-black/10 bg-[#faf9f4]/95 p-4 backdrop-blur-md sm:px-6">
                        <form onSubmit={handleSend} className="relative flex items-center gap-3 max-w-4xl mx-auto">
                            <div className="flex-1 relative group">
                                <input
                                    type="text"
                                    value={inputValue}
                                    onChange={(e) => setInputValue(e.target.value)}
                                    placeholder="Describe what you want, your budget, condition, and location…"
                                    className="w-full rounded-2xl border border-black/15 bg-white px-5 py-4 text-[13px] text-[#171915] outline-none transition placeholder:text-black/35 focus:border-black"
                                />
                            </div>
                            <button
                                type="submit"
                                disabled={!inputValue.trim() || isLoading}
                                className={`grid h-12 w-12 place-items-center rounded-full transition active:scale-95 ${inputValue.trim() && !isLoading ? 'bg-[#d8ff55] text-black hover:-translate-y-0.5' : 'bg-black/5 text-black/20 cursor-not-allowed'}`}
                            >
                                {isLoading ? (
                                    <i className="fas fa-circle-notch fa-spin text-sm"></i>
                                ) : (
                                    <i className="fas fa-paper-plane text-sm"></i>
                                )}
                            </button>
                        </form>
                        <div className="flex justify-center items-center mt-4">
                            <p className="text-[8px] text-gray-400 font-black uppercase tracking-[0.2em] py-1.5 px-4 bg-slate-50 rounded-full border border-slate-100">
                                Scout can search, compare, and call sellers with your approval
                            </p>
                        </div>
                    </div>
                </div>

                {/* Custom Reset Modal */}
                {showResetModal && (
                    <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-overlay backdrop-blur-sm animate-fade-in">
                        <div className="bg-white rounded-[2rem] shadow-hard border border-gray-100 max-w-sm w-full p-8 animate-fade-in-up">
                            <div className="w-16 h-16 bg-red-50 text-red-500 rounded-2xl flex items-center justify-center mx-auto mb-6">
                                <i className="fas fa-trash-alt text-2xl"></i>
                            </div>
                            <h3 className="text-xl font-bold text-center text-dark-900 mb-2">New Conversation?</h3>
                            <p className="text-gray-500 text-center text-sm mb-8">
                                Are you sure you want to start a new chat? This will clear your current conversation history.
                            </p>
                            <div className="flex flex-col space-y-3">
                                <button
                                    onClick={confirmNewChat}
                                    className="w-full py-4 bg-red-500 hover:bg-red-600 text-white font-bold rounded-2xl transition-all shadow-lg shadow-red-100"
                                >
                                    Yes, Start New Chat
                                </button>
                                <button
                                    onClick={() => setShowResetModal(false)}
                                    className="w-full py-4 bg-gray-50 hover:bg-gray-100 text-gray-600 font-bold rounded-2xl transition-all"
                                >
                                    Cancel
                                </button>
                            </div>
                        </div>
                    </div>
                )}
            </div>
        </DashboardLayout>
    );
};

export default Chatbot;
