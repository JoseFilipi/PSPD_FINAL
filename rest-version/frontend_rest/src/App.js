import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { HelpCircle, RefreshCcw, Keyboard as KeyboardIcon } from 'lucide-react';
import Chat from './Chat';
import Spectator from './Spectator';
import VirtualKeyboard from './VirtualKeyboard';
import './App.css';

function App() {
  const [gameState, setGameState] = useState(null);
  const [guess, setGuess] = useState('');
  const [wordGuess, setWordGuess] = useState('');
  const [modo, setModo] = useState('jogar'); // 'jogar' ou 'espectador'
  const [usedLetters, setUsedLetters] = useState([]);

  const StatusPill = ({ state }) => {
    const getStatusInfo = () => {
      switch(state) {
        case 'VITORIA': return { label: 'Você venceu!', className: 'won' };
        case 'DERROTA': return { label: 'Fim de jogo', className: 'lost' };
        default: return { label: 'Em jogo', className: 'playing' };
      }
    };
    
    const { label, className } = getStatusInfo();
    
    return (
      <span className={`status-pill ${className}`}>
        <KeyboardIcon size={16} /> {label}
      </span>
    );
  };

  const finalizarJogoAtual = async () => {
    if (gameState && gameState.id_jogo) {
      try {
        await fetch('/jogo/finalizar', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ id_jogo: gameState.id_jogo })
        });
        setGameState(null);
        setUsedLetters([]);
      } catch (error) {
        console.log("Erro ao finalizar jogo:", error);
      }
    }
  };

  const handleKeyboardClick = async (letter) => {
    if (usedLetters.includes(letter) || !gameState || gameState.status !== 'JOGANDO') return;

    try {
      const response = await fetch('/jogo/letra', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id_jogo: gameState.id_jogo, letra: letter }),
      });
      const data = await response.json();
      // Preservar id_jogo_with_secret para o chat continuar funcionando
      if (gameState.id_jogo_with_secret && !data.id_jogo_with_secret) {
        data.id_jogo_with_secret = gameState.id_jogo_with_secret;
      }
      setGameState(data);
      setUsedLetters([...usedLetters, letter]);
    } catch (error) {
      console.error("Erro ao adivinhar letra:", error);
    }
  };

  const handleModoChange = (novoModo) => {
    if (modo === 'jogar' && novoModo === 'espectador') {
      finalizarJogoAtual();
    }
    setModo(novoModo);
  };

  const handleNewGame = async () => {
    try {
      // Se já existe um jogo ativo, finaliza ele primeiro
      if (gameState && gameState.id_jogo) {
        try {
          await fetch('/jogo/finalizar', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ id_jogo: gameState.id_jogo })
          });
        } catch (error) {
          console.log("Erro ao finalizar jogo anterior:", error);
        }
      }

      const response = await fetch('/jogo/novo', { 
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({})
      }); 
      const data = await response.json();
      setGameState(data);
      setUsedLetters([]);
    } catch (error) {
      console.error("Erro ao iniciar novo jogo:", error);
      alert("Não foi possível conectar ao servidor. Verifique se o backend está rodando.");
    }
  };

  const handleGuess = async (e) => {
    e.preventDefault();
    if (guess.length !== 1 || !gameState || gameState.status !== 'JOGANDO') return;

    try {
      const response = await fetch('/jogo/letra', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id_jogo: gameState.id_jogo, letra: guess }),
      });
      const data = await response.json();
      // Preservar id_jogo_with_secret
      if (gameState.id_jogo_with_secret && !data.id_jogo_with_secret) {
        data.id_jogo_with_secret = gameState.id_jogo_with_secret;
      }
      setGameState(data);
      setGuess('');
    } catch (error) {
      console.error("Erro ao adivinhar letra:", error);
    }
  };

  const handleWordGuess = async (e) => {
    e.preventDefault();
    if (wordGuess.length === 0 || !gameState || gameState.status !== 'JOGANDO') return;

    try {
      const response = await fetch('/jogo/palavra', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id_jogo: gameState.id_jogo, palpite: wordGuess.toUpperCase() }),
      });
      const data = await response.json();
      // Preservar id_jogo_with_secret
      if (gameState.id_jogo_with_secret && !data.id_jogo_with_secret) {
        data.id_jogo_with_secret = gameState.id_jogo_with_secret;
      }
      setGameState(data);
      setWordGuess('');
    } catch (error) {
      console.error("Erro ao adivinhar palavra:", error);
    }
  };

  return (
    <div className="App">
      <header className="App-header">
        <div className="header-left">
          <motion.div 
            initial={{ opacity: 0, y: -6 }} 
            animate={{ opacity: 1, y: 0 }} 
            className="header-icon"
          >
            <HelpCircle size={20} />
          </motion.div>
          <div className="header-title">
            <h1>Jogo da Forca - REST</h1>
            <p className="header-subtitle">Versão REST para comparação de performance</p>
          </div>
        </div>
        <div className="header-right">
          {gameState && <StatusPill state={gameState.status} />}
          <div className="mode-selector">
            <button 
              onClick={() => handleModoChange('jogar')} 
              className={modo === 'jogar' ? 'active' : ''}
            >
              ▶ Jogar
            </button>
            <button 
              onClick={() => handleModoChange('espectador')} 
              className={modo === 'espectador' ? 'active' : ''}
            >
              ◉ Espectador
            </button>
          </div>
        </div>
      </header>
      
      <main>
        {modo === 'jogar' ? (
          <>
            <div className="game-controls">
              <button onClick={handleNewGame}>
                <RefreshCcw size={16} /> Novo Jogo
              </button>
            </div>
            
            {gameState ? (
              <div className="game-layout">
                <div className="game-main">
                  <div className="card">
                    <div className="game-display">
                      <div className="word-display">
                        {gameState.palavra_mascarada.split('').map((char, index) => (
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
                                className={`error-dot ${i < (7 - gameState.tentativas_restantes) ? 'active' : ''}`}
                              />
                            ))}
                          </div>
                        </div>
                        <div className="info-item">
                          <span className="info-label">ID do Jogo</span>
                          <span className="game-id-badge">{gameState.id_jogo}</span>
                        </div>
                      </div>
                    </div>
                  </div>
                  
                  {gameState.status === 'JOGANDO' ? (
                    <>
                      <div className="card">
                        <VirtualKeyboard 
                          onLetterClick={handleKeyboardClick}
                          usedLetters={usedLetters}
                          wrongLetters={gameState.letras_erradas.split('')}
                        />
                      </div>
                      
                      <div className="word-guess-section card">
                        <h3>Ou tente adivinhar a palavra completa:</h3>
                        <form onSubmit={handleWordGuess} className="word-guess-form">
                          <input
                            type="text"
                            value={wordGuess}
                            onChange={(e) => setWordGuess(e.target.value.toUpperCase())}
                            placeholder="Digite a palavra completa"
                            className="word-input"
                          />
                          <button type="submit" className="word-submit-btn btn-primary">
                            → Tentar Palavra
                          </button>
                        </form>
                      </div>
                    </>
                  ) : (
                    <div className="game-over card">
                      <h2>{gameState.status === 'VITORIA' ? '✓ VOCÊ VENCEU!' : '✗ FIM DE JOGO!'}</h2>
                    </div>
                  )}
                </div>

                <div className="game-sidebar">
                  <Chat gameState={gameState} />
                </div>
              </div>
            ) : (
              <div className="welcome-screen card">
                <h2>Bem-vindo ao Jogo da Forca!</h2>
                <p>Clique em "Novo Jogo" para começar</p>
              </div>
            )}
          </>
        ) : (
          <Spectator />
        )}
      </main>
    </div>
  );
}

export default App;