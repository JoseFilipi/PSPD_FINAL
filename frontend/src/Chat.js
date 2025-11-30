import React, { useState, useEffect } from 'react';
import { Send } from 'lucide-react';
import { io } from 'socket.io-client';

const socket = io();

function Chat({ gameState }) {
  const [messages, setMessages] = useState([]);
  const [currentMessage, setCurrentMessage] = useState('');

  useEffect(() => {
    socket.on('chat_response', (response) => {
      setMessages((prevMessages) => [...prevMessages, response]);
    });

    return () => {
      socket.off('chat_response');
    };
  }, []);

  const handleSendMessage = (e) => {
    e.preventDefault();
    if (currentMessage.trim() && gameState) {
      const messagePayload = {
        autor: 'jogador',
        texto: currentMessage,
        id_jogo: gameState.id_jogo,
        palavra_mascarada: gameState.palavra_mascarada,
      };
      
      // Emite um evento 'chat_message' para o servidor com os dados
      socket.emit('chat_message', messagePayload);
      
      // Adiciona a própria mensagem à lista para exibição imediata
      setMessages((prevMessages) => [...prevMessages, messagePayload]);
      setCurrentMessage('');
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
          disabled={!gameState}
          className="chat-input"
        />
        <button type="submit" disabled={!gameState} className="chat-send-btn">
          <Send size={16} />
        </button>
      </form>
    </div>
  );
}

export default Chat;