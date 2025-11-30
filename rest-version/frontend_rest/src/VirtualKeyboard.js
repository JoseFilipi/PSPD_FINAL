import React from 'react';

function VirtualKeyboard({ onLetterClick, usedLetters, wrongLetters }) {
  const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('');

  const getLetterStatus = (letter) => {
    if (wrongLetters.includes(letter)) return 'wrong';
    if (usedLetters.includes(letter)) return 'used';
    return 'available';
  };

  return (
    <div className="virtual-keyboard">
      <h3>Clique nas letras:</h3>
      <div className="keyboard-grid">
        {alphabet.map((letter) => {
          const status = getLetterStatus(letter);
          return (
            <button
              key={letter}
              className={`keyboard-key ${status}`}
              onClick={() => onLetterClick(letter)}
              disabled={status !== 'available'}
            >
              {letter}
            </button>
          );
        })}
      </div>
    </div>
  );
}

export default VirtualKeyboard;
