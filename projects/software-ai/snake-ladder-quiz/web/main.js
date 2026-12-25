// Game state
let gameState = {
    players: [],
    currentPlayerIndex: 0,
    diceRoll: 0,
    questionActive: false,
    selectedOption: undefined,
    correctAnswer: null
};

// Snake and ladder positions (start: end)
const SNAKES = {
    16: 6, 47: 26, 49: 11, 56: 53, 62: 19, 64: 60, 87: 24, 93: 73, 95: 75, 98: 78
};

const LADDERS = {
    1: 38, 4: 14, 9: 31, 21: 42, 28: 84, 36: 44, 51: 67, 71: 91, 80: 100
};

// Initialize the app when the DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    initializePreGame();
    setupEventListeners();
});

function initializePreGame() {
    const numPlayersSelect = document.getElementById('num-players');
    numPlayersSelect.addEventListener('change', updatePlayerForms);
    updatePlayerForms();
}

function updatePlayerForms() {
    const numPlayers = parseInt(document.getElementById('num-players').value);
    const playerForms = document.getElementById('player-forms');
    playerForms.innerHTML = '';

    for (let i = 0; i < numPlayers; i++) {
        const playerDiv = document.createElement('div');
        playerDiv.className = 'form-group';
        playerDiv.innerHTML = `
            <label for="player-${i + 1}">Player ${i + 1} Name:</label>
            <input type="text" id="player-${i + 1}-name" placeholder="Enter name" required>
            <label for="player-${i + 1}-class">Class:</label>
            <select id="player-${i + 1}-class" required>
                <option value="6">6th Class</option>
                <option value="7">7th Class</option>
                <option value="8">8th Class</option>
                <option value="9">9th Class</option>
                <option value="10">10th Class</option>
            </select>
        `;
        playerForms.appendChild(playerDiv);
    }
}

function setupEventListeners() {
    document.getElementById('start-game').addEventListener('click', startGame);
    document.getElementById('dice').addEventListener('click', rollDice);
    document.getElementById('submit-answer').addEventListener('click', submitAnswer);
}

async function startGame() {
    const numPlayers = parseInt(document.getElementById('num-players').value);
    const players = [];
    
    // Validate player names and collect data
    for (let i = 0; i < numPlayers; i++) {
        const name = document.getElementById(`player-${i + 1}-name`).value.trim();
        const playerClass = document.getElementById(`player-${i + 1}-class`).value;
        
        if (!name) {
            alert(`Please enter a name for Player ${i + 1}`);
            return;
        }
        
        players.push({
            name: name,
            class: parseInt(playerClass)
        });
    }
    
    try {
        // Initialize game with backend
        const success = await eel.start_game(players)();
        
        if (success) {
            // Update local game state
            const state = await eel.get_game_state()();
            gameState.players = state.players;
            gameState.currentPlayerIndex = state.current_player;
            
            // Hide pre-game screen, show game screen
            document.getElementById('pre-game').classList.add('hidden');
            document.getElementById('game-screen').classList.remove('hidden');
            
            // Initialize the game board
            createBoard();
            updateScoreboard();
        }
    } catch (error) {
        console.error('Error starting game:', error);
        alert('Failed to start game. Please check console for details.');
    }
}

function createBoard() {
    const board = document.getElementById('board');
    board.innerHTML = '';
    
    // Create 10x10 grid in boustrophedon order
    for (let row = 9; row >= 0; row--) {
        const isReversed = row % 2 !== 0;
        const start = isReversed ? 9 : 0;
        const end = isReversed ? -1 : 10;
        const step = isReversed ? -1 : 1;
        
        for (let col = start; col !== end; col += step) {
            const cellNumber = row * 10 + (isReversed ? (9 - col) : col) + 1;
            const cell = document.createElement('div');
            cell.className = 'cell';
            cell.id = `cell-${cellNumber}`;
            cell.textContent = cellNumber;
            
            // Add snake or ladder class if applicable
            if (SNAKES[cellNumber]) {
                cell.classList.add('snake');
                cell.title = `Snake to ${SNAKES[cellNumber]}`;
            } else if (LADDERS[cellNumber]) {
                cell.classList.add('ladder');
                cell.title = `Ladder to ${LADDERS[cellNumber]}`;
            }
            
            board.appendChild(cell);
        }
    }
}

function updateScoreboard() {
    const scoreboard = document.getElementById('scoreboard');
    scoreboard.innerHTML = '<h3>Scoreboard</h3>';
    
    gameState.players.forEach((player, index) => {
        const playerDiv = document.createElement('div');
        playerDiv.className = `score-item ${index === gameState.currentPlayerIndex ? 'current-turn' : ''}`;
        playerDiv.innerHTML = `
            <span>${player.name} (${player.class}th)</span>
            <span>Position: ${player.position}</span>
        `;
        scoreboard.appendChild(playerDiv);
    });
    
    // Update current player display
    if (gameState.players.length > 0) {
        const currentPlayer = gameState.players[gameState.currentPlayerIndex];
        document.getElementById('current-player').textContent = `${currentPlayer.name}'s Turn`;
    }
}

async function rollDice() {
    if (gameState.questionActive) return;
    
    const dice = document.getElementById('dice');
    dice.classList.add('rolling');
    dice.textContent = '🎲';
    
    // Disable dice during animation
    dice.style.pointerEvents = 'none';
    
    // Simulate dice roll animation
    await new Promise(resolve => setTimeout(resolve, 1000));
    
    // Get random number between 1 and 6
    const roll = Math.floor(Math.random() * 6) + 1;
    gameState.diceRoll = roll;
    
    // Show dice result
    dice.textContent = roll;
    
    // Get question before moving
    await showQuestion();
}

async function showQuestion() {
    const currentPlayer = gameState.players[gameState.currentPlayerIndex];
    const targetPosition = Math.min(currentPlayer.position + gameState.diceRoll, 100);
    
    try {
        // Show loading state
        document.getElementById('question-text').textContent = 'Loading question...';
        document.getElementById('options-container').innerHTML = '';
        document.getElementById('question-modal').classList.remove('hidden');
        gameState.questionActive = true;
        
        // Get question from backend
        const question = await eel.get_question(currentPlayer.class, targetPosition)();
        
        // Display question
        document.getElementById('question-text').textContent = question.question;
        const optionsContainer = document.getElementById('options-container');
        optionsContainer.innerHTML = '';
        
        // Add options
        question.options.forEach((option, index) => {
            const optionDiv = document.createElement('div');
            optionDiv.className = 'option';
            optionDiv.textContent = option;
            optionDiv.dataset.index = index;
            optionDiv.addEventListener('click', () => selectOption(optionDiv));
            optionsContainer.appendChild(optionDiv);
        });
        
        // Store correct answer index
        gameState.correctAnswer = question.answer_index;
        
    } catch (error) {
        console.error('Error getting question:', error);
        alert('Error loading question. Please try again.');
        resetDice();
    }
}

function selectOption(optionDiv) {
    // Remove selected class from all options
    document.querySelectorAll('.option').forEach(opt => {
        opt.classList.remove('selected');
    });
    
    // Add selected class to clicked option
    optionDiv.classList.add('selected');
    gameState.selectedOption = parseInt(optionDiv.dataset.index);
}

async function submitAnswer() {
    if (gameState.selectedOption === undefined) {
        alert('Please select an answer');
        return;
    }
    
    const isCorrect = gameState.selectedOption === gameState.correctAnswer;
    const currentPlayer = gameState.players[gameState.currentPlayerIndex];
    let newPosition = Math.min(currentPlayer.position + gameState.diceRoll, 100);
    
    // Apply snake or ladder if landed on one
    if (isCorrect) {
        if (SNAKES[newPosition]) {
            newPosition = SNAKES[newPosition];
        } else if (LADDERS[newPosition]) {
            newPosition = LADDERS[newPosition];
        }
    } else {
        newPosition = 0; // Reset to start if wrong answer
    }
    
    try {
        // Update game state
        const result = await eel.record_answer(
            gameState.currentPlayerIndex,
            isCorrect,
            newPosition
        )();
        
        // Update local game state
        gameState.players = result.players;
        gameState.currentPlayerIndex = result.current_player;
        
        // Update UI
        updatePlayerPositions();
        updateScoreboard();
        
        // Hide question modal
        document.getElementById('question-modal').classList.add('hidden');
        gameState.questionActive = false;
        
        // Reset dice and selection
        resetDice();
        
        // Check for winner
        if (result.game_over) {
            const winner = result.players.find(p => p.position >= 100);
            if (winner) {
                setTimeout(() => {
                    alert(`🎉 Game Over! ${winner.name} wins! 🎉`);
                }, 500);
            }
        }
    } catch (error) {
        console.error('Error updating game state:', error);
        alert('An error occurred. Please try again.');
    }
}

function updatePlayerPositions() {
    // Clear all player positions
    document.querySelectorAll('.cell').forEach(cell => {
        cell.className = cell.className.replace(/\bplayer-\d+\b/g, '');
    });
    
    // Update player positions
    gameState.players.forEach((player, index) => {
        if (player.position > 0 && player.position <= 100) {
            const cell = document.getElementById(`cell-${player.position}`);
            if (cell) {
                cell.classList.add(`player-${index + 1}`);
            }
        }
    });
}

function resetDice() {
    const dice = document.getElementById('dice');
    dice.textContent = '🎲';
    dice.style.pointerEvents = 'auto';
    gameState.selectedOption = undefined;
}

// Expose functions to Python
window.eel = eel;

// Initialize eel with the Python file
eel.init();
