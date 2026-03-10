import { useState, useEffect } from 'react'
import './App.css'

function App() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [thoughtProcess, setThoughtProcess] = useState('')
  const [requiresConfirmation, setRequiresConfirmation] = useState(false)
  const [isThinking, setIsThinking] = useState(false)

  useEffect(() => {
    // 获取历史记录
    const fetchHistory = async () => {
      try {
        const response = await fetch('/api/history');
        const data = await response.json();
        setMessages(data.map(item => ({ text: item.content, sender: item.sender.toLowerCase() })));
      } catch (error) {
        console.error('Error fetching history:', error);
      }
    };
    fetchHistory();
  }, []);

  const handleSend = async () => {
    if (input.trim() && !isThinking) {
      const userMessage = { text: input, sender: 'user' };
      setMessages(prev => [...prev, userMessage]);
      setInput('');
      setIsThinking(true);
      setThoughtProcess('AI is thinking...');

      try {
        const response = await fetch('/api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: input }),
        });
        const data = await response.json();

        setThoughtProcess(data.thoughtProcess);
        setRequiresConfirmation(data.requiresConfirmation);
        if (!data.requiresConfirmation) {
          setMessages(prev => [...prev, { text: data.response, sender: 'ai' }]);
          setIsThinking(false);
        }
      } catch (error) {
        console.error('Error fetching AI response:', error);
        setMessages(prev => [...prev, { text: 'Error: Could not connect to the server.', sender: 'ai' }]);
        setIsThinking(false);
      }
    }
  };

  const handleConfirmation = async (confirmed) => {
    setRequiresConfirmation(false);
    setIsThinking(true);
    setThoughtProcess('Processing your decision...');

    try {
      const response = await fetch('/api/confirm', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ confirmed }),
      });
      const data = await response.json();

      setThoughtProcess(data.thoughtProcess);
      setMessages(prev => [...prev, { text: data.response, sender: 'ai' }]);
    } catch (error) {
      console.error('Error sending confirmation:', error);
      setMessages(prev => [...prev, { text: 'Error processing your confirmation.', sender: 'ai' }]);
    }
    setIsThinking(false);
  };

  return (
    <div className="App">
      <div className="chat-window">
        {messages.map((msg, index) => (
          <div key={index} className={`message ${msg.sender}`}>
            {msg.text}
          </div>
        ))}
        {isThinking && <div className="message ai">{thoughtProcess}</div>}
      </div>
      {requiresConfirmation && (
        <div className="confirmation-area">
          <p>A sensitive tool is about to be used. Do you want to proceed?</p>
          <button onClick={() => handleConfirmation(true)}>Confirm</button>
          <button onClick={() => handleConfirmation(false)}>Reject</button>
        </div>
      )}
      <div className="input-area">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={(e) => e.key === 'Enter' && handleSend()}
          disabled={isThinking || requiresConfirmation}
        />
        <button onClick={handleSend} disabled={isThinking || requiresConfirmation}>Send</button>
      </div>
    </div>
  )
}

export default App
