import React, { useState } from 'react';
import { Send } from 'lucide-react';

function Chat({ gameState }) {
  const [messages, setMessages] = useState([]);
  const [currentMessage, setCurrentMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (currentMessage.trim() && gameState && !isLoading) {
      const messagePayload = {
        autor: 'jogador',
        texto: currentMessage,
        id_jogo: gameState.id_jogo_with_secret || gameState.id_jogo,
        palavra_mascarada: gameState.palavra_mascarada,
      };
      
      // Adiciona a própria mensagem à lista para exibição imediata
      setMessages((prevMessages) => [...prevMessages, messagePayload]);
      setCurrentMessage('');
      setIsLoading(true);
      
      try {
        // Envia mensagem via HTTP REST
        const response = await fetch('/chat/message', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(messagePayload)
        });
        
        const data = await response.json();
        
        // Adiciona a resposta do bot
        if (data.bot_response) {
          setMessages((prevMessages) => [...prevMessages, data.bot_response]);
        }
      } catch (error) {
        console.error('Erro ao enviar mensagem:', error);
        setMessages((prevMessages) => [...prevMessages, {
          autor: 'sistema',
          texto: 'Erro ao enviar mensagem. Tente novamente.'
        }]);
      } finally {
        setIsLoading(false);
      }
    }
  };

  return (
    <div className="chat-container card">
      <div className="chat-header">
        <h3>◐ Chat de Dicas</h3>
      </div>
      <div className="messages">
        {messages.map((msg, index) => (
          <div key={index} className={`message ${msg.autor}`}>
            <strong>{msg.autor === 'jogador' ? 'Você' : '◉ Bot'}:</strong> {msg.texto}
          </div>
        ))}
      </div>
      <form onSubmit={handleSendMessage} className="chat-input-form">
        <input
          type="text"
          value={currentMessage}
          onChange={(e) => setCurrentMessage(e.target.value)}
          placeholder="Peça uma dica sobre a palavra..."
          disabled={!gameState || isLoading}
          className="chat-input"
        />
        <button type="submit" disabled={!gameState || isLoading} className="chat-send-btn">
          {isLoading ? '...' : <Send size={16} />}
        </button>
      </form>
    </div>
  );
}

export default Chat;