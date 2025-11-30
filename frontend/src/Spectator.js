import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { Eye, Wifi, WifiOff, Keyboard as KeyboardIcon } from 'lucide-react';
import { io } from 'socket.io-client';

function Spectator() {
  const [socket, setSocket] = useState(null);
  const [jogoEscolhido, setJogoEscolhido] = useState(null);
  const [estadoJogo, setEstadoJogo] = useState(null);
  const [conectado, setConectado] = useState(false);
  const [gameIdInput, setGameIdInput] = useState('');

  const StatusPill = ({ state }) => {
    const getStatusInfo = () => {
      switch(state) {
        case 'VITORIA': return { label: 'Jogador venceu!', className: 'won' };
        case 'DERROTA': return { label: 'Fim de jogo', className: 'lost' };
        default: return { label: 'Assistindo', className: 'playing' };
      }
    };
    
    const { label, className } = getStatusInfo();
    
    return (
      <span className={`status-pill ${className}`}>
        <Eye size={16} /> {label}
      </span>
    );
  };

  const conectarComoEspectador = (gameId) => {
    if (socket) {
      socket.disconnect();
    }

    const newSocket = io();
    setSocket(newSocket);
    setJogoEscolhido(gameId);
    setConectado(true);

    // Conectar como espectador
    newSocket.emit('espectador_conectar', { id_jogo: gameId });

    // Escutar updates do jogo
    newSocket.on('jogo_update', (update) => {
      setEstadoJogo(update);
    });

    // Escutar erros
    newSocket.on('espectador_erro', (erro) => {
      alert(`Erro: ${erro.erro}`);
      desconectar();
    });

    return () => {
      newSocket.disconnect();
    };
  };

  const desconectar = () => {
    if (socket) {
      socket.disconnect();
      setSocket(null);
    }
    setJogoEscolhido(null);
    setEstadoJogo(null);
    setConectado(false);
    setGameIdInput('');
  };

  const conectarPorId = (e) => {
    e.preventDefault();
    if (gameIdInput.trim()) {
      conectarComoEspectador(gameIdInput.trim());
    }
  };

  if (conectado && estadoJogo) {
    return (
      <div className="spectator-view">
        <div className="spectator-header">
          <div className="spectator-info">
            <motion.div 
              initial={{ opacity: 0, scale: 0.8 }} 
              animate={{ opacity: 1, scale: 1 }} 
              className="connection-indicator"
            >
              <Wifi size={16} />
            </motion.div>
            <div>
              <h2>Assistindo {jogoEscolhido}</h2>
              <p className="spectator-subtitle">Modo espectador ativo</p>
            </div>
          </div>
          <div className="spectator-controls">
            <StatusPill state={estadoJogo.status} />
            <button onClick={desconectar} className="disconnect-btn">
              <WifiOff size={16} /> Desconectar
            </button>
          </div>
        </div>

        <div className="spectator-game card">
          <div className="game-display">
            <div className="word-display">
              {estadoJogo.palavra_mascarada.split('').map((char, index) => (
                <div key={index} className="letter-slot">
                  {char}
                </div>
              ))}
            </div>
            <div className="game-info">
              <div className="info-item">
                <span className="info-label">Erros</span>
                <div className="error-dots">
                  {Array.from({ length: 6 }).map((_, i) => (
                    <div 
                      key={i} 
                      className={`error-dot ${i < (7 - estadoJogo.tentativas_restantes) ? 'active' : ''}`}
                    />
                  ))}
                </div>
              </div>
              <div className="info-item">
                <span className="info-label">Letras Erradas</span>
                <span className="wrong-letters">
                  {estadoJogo.letras_erradas || 'Nenhuma'}
                </span>
              </div>
            </div>
          </div>

          {estadoJogo.status !== 'JOGANDO' && (
            <motion.div 
              initial={{ opacity: 0, y: 20 }} 
              animate={{ opacity: 1, y: 0 }} 
              className={`game-over-banner ${estadoJogo.status === 'VITORIA' ? 'victory' : 'defeat'}`}
            >
              {estadoJogo.status === 'VITORIA' ? 'Jogador Venceu!' : 'Fim de Jogo!'}
            </motion.div>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="spectator-connect">
      <div className="connect-card card">
        <div className="connect-header">
          <motion.div 
            initial={{ opacity: 0, scale: 0.8 }} 
            animate={{ opacity: 1, scale: 1 }} 
            className="connect-icon"
          >
            <Eye size={24} />
          </motion.div>
          <div>
            <h2>Modo Espectador</h2>
            <p className="connect-subtitle">Assista jogos em tempo real</p>
          </div>
        </div>

        <div className="connect-form">
          <div className="form-section">
            <label className="form-label">ID do Jogo</label>
            <form onSubmit={conectarPorId} className="id-input-form">
              <input
                type="text"
                value={gameIdInput}
                onChange={(e) => setGameIdInput(e.target.value)}
                placeholder="Digite o ID do jogo (ex: jogo-1)"
                className="game-id-input"
              />
              <button type="submit" className="connect-btn">
                <Wifi size={16} /> Conectar
              </button>
            </form>
            <p className="help-text">
              Peça o ID do jogo para o jogador e digite aqui para assistir em tempo real.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Spectator;
