import React, { useState, useEffect, useRef } from "react";
import axios from "axios";


const ChatUI = () => {
  const [messages, setMessages] = useState(() => {
    // Load from localStorage immediately when component initializes
    // Mark restored messages so we can highlight them briefly for UX
    const savedMessages = localStorage.getItem("chatMessages");
    if (savedMessages) {
      try {
        const parsed = JSON.parse(savedMessages);
        if (Array.isArray(parsed)) {
          return parsed.map((m) => ({ ...m, restored: true }));
        }
        return [];
      } catch (error) {
        console.log("Error loading messages from localStorage:", error);
        return [];
      }
    }
    return [];
  });
  
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [isRestoring, setIsRestoring] = useState(true);

  // Save messages to localStorage whenever they change
  useEffect(() => {
    localStorage.setItem("chatMessages", JSON.stringify(messages));
    // Mark as done restoring after first render with messages
    if (isRestoring) {
      setIsRestoring(false);
    }
  }, [messages, isRestoring]);

  // Auto-scroll to bottom when messages update
  const messagesEndRef = useRef(null);
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // Clear the temporary 'restored' flag after a short delay so highlight fades
  useEffect(() => {
    if (!messages.some((m) => m.restored)) return;
    const t = setTimeout(() => {
      setMessages((prev) => prev.map((m) => (m.restored ? { ...m, restored: false } : m)));
    }, 1200);
    return () => clearTimeout(t);
  }, [messages]);

  const formatTime = (date) => {
    return new Date(date).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  const handleClearChat = () => {
    if (messages.length === 0) return;
    const confirmed = window.confirm("Are you sure you want to clear all messages? This cannot be undone.");
    if (confirmed) {
      setMessages([]);
      localStorage.removeItem("chatMessages");
    }
  };

  const handleSend = async () => {

    if (input.trim() === "") return;

    const userMessage = {
      role: "user",
      text: input,
      timestamp: new Date().toISOString()
    };
    
    const newMessages = [...messages, userMessage];
    setMessages(newMessages);
    setInput("");
    setIsLoading(true);
    
    try {
      const res = await axios.post("http://127.0.0.1:8000/chat", {
        message: input,
      });

      const botMessage = {
        role: "bot",
        text: res.data.answer,
        timestamp: new Date().toISOString()
      };
      setMessages([...newMessages, botMessage]);
    } catch (error) {
      console.log("Error talking to backend:", error);
    } finally {
      setIsLoading(false);
    }
  };


  return (
    <div className="flex flex-col h-[600px] w-[500px] border rounded-xl mx-auto mt-10 shadow-lg">
      
      {/* Header with Clear Button */}
      <div className="flex justify-between items-center border-b p-3 bg-white rounded-t-xl">
        <div className="flex flex-col">
          <h2 className="text-lg font-semibold text-gray-700">Chat</h2>
          {isRestoring && (
            <p className="text-xs text-gray-400 mt-0.5">Restoring previous messages...</p>
          )}
          {!isRestoring && messages.length > 0 && (
            <p className="text-xs text-gray-400 mt-0.5">{messages.length} message{messages.length !== 1 ? 's' : ''}</p>
          )}
        </div>
        <button
          onClick={handleClearChat}
          disabled={messages.length === 0}
          className="text-sm bg-red-500 text-white px-3 py-1 rounded hover:bg-red-600 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors"
        >
          Clear Chat
        </button>
      </div>
      
      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto p-4 bg-gray-50 flex flex-col">
        {/* Welcome Message when chat is empty */}
        {!isRestoring && messages.length === 0 && (
          <div className="flex items-center justify-center h-full text-center">
            <div className="text-gray-400">
              <p className="text-lg font-semibold mb-2">👋 Welcome to ChatBot</p>
              <p className="text-sm">Start a conversation by typing a message below</p>
            </div>
          </div>
        )}

        {/* Messages List */}
        {messages.length > 0 && (
          <div className="animate-fade-in">
            {messages.map((msg, index) => (
              <div
                key={index}
                className={`flex flex-col mb-2 ${
                  msg.role === "user" ? "items-end" : "items-start"
                }`}
              >
                <div
                  className={`p-2 rounded w-fit max-w-[80%] transition-colors duration-500 ${
                    msg.role === "user"
                      ? msg.restored
                        ? "bg-yellow-50 ring-1 ring-yellow-200"
                        : "bg-blue-100"
                      : msg.restored
                      ? "bg-yellow-50 ring-1 ring-yellow-200"
                      : "bg-gray-200"
                  }`}
                >
                  {msg.text}
                </div>
                <span className="text-xs text-gray-500 mt-1 px-2">
                  {formatTime(msg.timestamp)}
                </span>
              </div>
            ))}
          </div>
        )}

        {/* Typing Indicator */}
        {isLoading && (
          <div className="flex flex-col mb-2 items-start">
            <div className="p-2 rounded bg-gray-200 flex gap-1">
              <span className="w-2 h-2 bg-gray-600 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></span>
              <span className="w-2 h-2 bg-gray-600 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></span>
              <span className="w-2 h-2 bg-gray-600 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></span>
            </div>
            <span className="text-xs text-gray-400 mt-1 px-2">Bot is typing...</span>
          </div>
        )}

        <div ref={messagesEndRef} />

      </div>

      
      <div className="flex border-t p-2 gap-2">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey && !isLoading) {
              e.preventDefault();
              handleSend();
            }
          }}
          disabled={isLoading}
          className="flex-1 border rounded px-2 py-1 resize-none overflow-hidden disabled:bg-gray-100 disabled:text-gray-500"
          placeholder="Type your message... (Enter to send, Shift+Enter for newline)"
          rows={1}
          style={{
            minHeight: '38px',
            height: 'auto',
            maxHeight: '150px'
          }}
        />
        <button
          onClick={handleSend}
          disabled={isLoading || input.trim() === ""}
          className="bg-blue-600 text-white px-4 py-1 rounded hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors whitespace-nowrap"
        >
          {isLoading ? "Sending..." : "Send"}
        </button>
      </div>
    </div>
  );
};

export default ChatUI;
 