import React, { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Eye, Wifi, WifiOff, Keyboard as KeyboardIcon } from 'lucide-react';

function Spectator() {
  const [jogoEscolhido, setJogoEscolhido] = useState(null);
  const [estadoJogo, setEstadoJogo] = useState(null);
  const [conectado, setConectado] = useState(false);
  const [gameIdInput, setGameIdInput] = useState('');
  const [erro, setErro] = useState(null);
  const pollingIntervalRef = useRef(null);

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

  const buscarEstadoJogo = async (gameId) => {
    try {
      console.log('Buscando estado do jogo:', gameId);
      const response = await fetch(`/espectador/${gameId}`);
      console.log('Resposta recebida:', response.status);
      
      if (response.ok) {
        const data = await response.json();
        console.log('Dados recebidos:', data);
        
        if (data.current_state) {
          setEstadoJogo(data.current_state);
          setErro(null);
        } else if (data.error) {
          setErro(data.error);
          alert(`Erro: ${data.error}`);
          desconectar();
        }
      } else {
        const data = await response.json();
        setErro(data.error || 'Jogo não encontrado');
        alert(`Erro: ${data.error || 'Jogo não encontrado'}`);
        desconectar();
      }
    } catch (error) {
      console.error('Erro ao buscar estado do jogo:', error);
      setErro('Erro de conexão');
      alert('Erro de conexão com o servidor');
    }
  };

  useEffect(() => {
    if (conectado && jogoEscolhido) {
      // Buscar imediatamente
      buscarEstadoJogo(jogoEscolhido);
      
      // Configurar polling a cada 2 segundos
      pollingIntervalRef.current = setInterval(() => {
        buscarEstadoJogo(jogoEscolhido);
      }, 2000);
    }

    return () => {
      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current);
      }
    };
  }, [conectado, jogoEscolhido]);

  const conectarComoEspectador = async (gameId) => {
    setJogoEscolhido(gameId);
    setConectado(true);
    setErro(null);
  };

  const desconectar = () => {
    if (pollingIntervalRef.current) {
      clearInterval(pollingIntervalRef.current);
    }
    setJogoEscolhido(null);
    setEstadoJogo(null);
    setConectado(false);
    setGameIdInput('');
    setErro(null);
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
