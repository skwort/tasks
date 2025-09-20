document.addEventListener("DOMContentLoaded", () => {
    // Function to initialise sortable lists
    function initSortable() {
        const lists = document.querySelectorAll('.task-list');
        lists.forEach((list) => {
            new Sortable(list, {
                group: 'tasks',
                animation: 150,
                handle: '.drag-handle',
                onEnd: function (evt) {
                    // Handle move within the same list
                    if (evt.to === evt.from) {
                        // Update ranks for all items in the list (reorder only)
                        Array.from(evt.from.children).forEach((child, index) => {
                            fetch(`/api/tasks`, {
                                method: 'PATCH',
                                headers: {
                                    'Content-Type': 'application/json',
                                },
                                body: JSON.stringify({
                                    id: child.id,
                                    category: evt.from.id,
                                    category_rank: index,
                                })
                            })
                        });

                    // Handle move between different lists
                    } else {
                        // Update ranks for items in the original list
                        Array.from(evt.to.children).forEach((child, index) => {
                            fetch(`/api/tasks`, {
                                method: 'PATCH',
                                headers: {
                                    'Content-Type': 'application/json',
                                },
                                body: JSON.stringify({
                                    id: child.id,
                                    category: evt.to.id,
                                    category_rank: index,
                                })
                            }).then((response) => {
                                console.log(response);
                            });
                        });

                        // Update ranks for items in the destination list
                        Array.from(evt.from.children).forEach((child, index) => {
                            fetch(`/api/tasks`, {
                                method: 'PATCH',
                                headers: {
                                    'Content-Type': 'application/json',
                                },
                                body: JSON.stringify({
                                    id: child.id,
                                    category: evt.from.id,
                                    category_rank: index,
                                })
                            })
                        });
                    }
                },
            });
        });
    }

    // Function to add delete event listener
    function addDeleteListener(li) {
        li.querySelector('.delete-btn').addEventListener('click', () => {
            const parent = li.parentElement;

            // DELETE the task
            fetch(`/api/tasks?id=${li.id}`, {
                method: 'DELETE',
            })
                .then((response) => {
                    if (!response.ok) {
                        throw new Error('Failed to delete task');
                    }
                    li.remove();

                    // Update the rank of remaining items
                    Array.from(parent.children).forEach((child, index) => {
                        fetch(`/api/tasks`, {
                            method: 'PATCH',
                            headers: {
                                'Content-Type': 'application/json',
                            },
                            body: JSON.stringify({
                                id: child.id,
                                category_rank: index,
                            }),
                        }).catch((error) =>
                            console.error('Error updating rank:', error)
                        );
                    });
                })
                .catch((error) => console.error('Error deleting task:', error));
        });
    }

    // Function to add blur event listener for editing
    function addEditListeners(li) {
        li.querySelectorAll('.card-title, .card-body').forEach((field) => {
            field.addEventListener('blur', () => {
                fetch('/api/tasks', {
                    method: 'PATCH',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        id: li.id,
                        title: li.querySelector('.card-title').innerText.replace(/\n{3,}/g, '\n\n'),
                        body: li.querySelector('.card-body').innerText.replace(/\n{3,}/g, '\n\n')
                    }),
                }).catch((error) => console.error('Error updating task:', error));
            });
        });
    }

    // Function to create a task card
    function createTaskCard(rank) {
        const li = document.createElement('li');
        li.id = Math.floor(Math.random() * 100000);
        li.innerHTML = `
            <div class="drag-handle">
                ⠿
                <button class="timer-btn" data-task-id="${li.id}">▶</button>
                <button class="delete-btn">✖</button>
            </div>
            <div class="card-title" contenteditable="true" placeholder="Title" spellcheck="false"></div>
            <div class="card-body" contenteditable="true" placeholder="Details" spellcheck="false"></div>
            <div class="timer-display" data-task-id="${li.id}">
                <span class="active-timer" style="visibility: hidden;">--:--:--</span>
                <span class="total-time">0m</span>
            </div>
        `;

        // Attach event listeners to the task card
        addDeleteListener(li);
        addEditListeners(li);
        addTimerListener(li);

        // POST the new task
        fetch('/api/tasks', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                id: li.id,
                category: "unsched",
                category_rank: rank,
                title: '',
                body: '',
                project_id: window.currentProjectId,
            }),
        }).catch((error) => console.error('Error creating task:', error));

        return li;
    }

    // Event listener for adding a new task
    document.getElementById('add-task-button').addEventListener('click', () => {
        const taskList = document.getElementById('unsched');
        const li = createTaskCard(taskList.children.length);
        taskList.appendChild(li);
    });

    // Initialise sortable lists and attach event listeners for pre-existing tasks
    function initialise() {
        document.querySelectorAll('.task-list li').forEach((li) => {
            addDeleteListener(li);
            addEditListeners(li);
            addTimerListener(li);
        });
        initSortable();
        loadTimerStates();
    }

    // Initialise everything on DOMContentLoaded
    initialise();
});

// Timer management functions
const TimerManager = {
    activeTimer: null,
    intervalId: null,

    // Local storage helpers
    saveActiveTimer: function(taskId, startTime) {
        localStorage.setItem('activeTimer', JSON.stringify({
            taskId: taskId,
            startTime: startTime
        }));
    },

    removeActiveTimer: function() {
        localStorage.removeItem('activeTimer');
    },

    getStoredActiveTimer: function() {
        const stored = localStorage.getItem('activeTimer');
        return stored ? JSON.parse(stored) : null;
    },

    // Format time helpers
    formatDuration: function(seconds) {
        const hours = Math.floor(seconds / 3600);
        const minutes = Math.floor((seconds % 3600) / 60);
        if (hours > 0) {
            return `${hours}h ${minutes}m`;
        }
        return `${minutes}m`;
    },

    formatActiveTimer: function(seconds) {
        const hours = Math.floor(seconds / 3600);
        const minutes = Math.floor((seconds % 3600) / 60);
        const secs = seconds % 60;
        return `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    },

    // Update UI for task with timer state
    updateTaskUI: function(taskId, hasActiveTimer, totalSeconds = 0, elapsedSeconds = 0) {
        const taskCard = document.getElementById(taskId.toString());
        if (!taskCard) return;

        const timerBtn = taskCard.querySelector('.timer-btn');
        const totalTimeDisplay = taskCard.querySelector('.total-time');
        const activeTimerDisplay = taskCard.querySelector('.active-timer');

        // Update total time display
        if (totalTimeDisplay) {
            totalTimeDisplay.textContent = this.formatDuration(totalSeconds);
        }

        if (hasActiveTimer) {
            // Task has active timer
            taskCard.classList.add('has-active-timer');
            timerBtn.textContent = '⏹';
            timerBtn.classList.add('active');
            activeTimerDisplay.style.visibility = 'visible';
            activeTimerDisplay.textContent = this.formatActiveTimer(elapsedSeconds);
        } else {
            // Task has no active timer
            taskCard.classList.remove('has-active-timer');
            timerBtn.textContent = '▶';
            timerBtn.classList.remove('active');
            activeTimerDisplay.style.visibility = 'hidden';
            activeTimerDisplay.textContent = '--:--:--';
        }
    },

    // Start timer for task
    startTimer: async function(taskId) {
        try {
            const response = await fetch(`/api/tasks/${taskId}/timer/start`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                }
            });

            const data = await response.json();

            if (response.ok) {
                this.activeTimer = {
                    taskId: parseInt(taskId),
                    startTime: new Date()  // Use current client time for immediate start
                };
                this.saveActiveTimer(taskId, new Date().toISOString());
                this.startLocalTimer();
                console.log('Timer started successfully');
            } else {
                alert(data.error);
            }
        } catch (error) {
            console.error('Error starting timer:', error);
            alert('Error starting timer. Please try again.');
        }
    },

    // Stop timer for task
    stopTimer: async function(taskId) {
        try {
            const response = await fetch(`/api/tasks/${taskId}/timer/stop`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                }
            });

            const data = await response.json();

            if (response.ok) {
                this.activeTimer = null;
                this.removeActiveTimer();
                this.stopLocalTimer();
                // Refresh task data to show updated total time
                await this.loadTaskTimerData(taskId);
                console.log('Timer stopped successfully');
            } else {
                alert(data.error);
            }
        } catch (error) {
            console.error('Error stopping timer:', error);
            alert('Error stopping timer. Please try again.');
        }
    },

    // Start local timer display updates
    startLocalTimer: function() {
        if (this.intervalId) {
            clearInterval(this.intervalId);
        }

        this.intervalId = setInterval(() => {
            if (this.activeTimer) {
                const elapsed = Math.floor((new Date() - this.activeTimer.startTime) / 1000);
                this.updateTaskUI(this.activeTimer.taskId, true, 0, elapsed);
            }
        }, 1000);
    },

    // Stop local timer display updates
    stopLocalTimer: function() {
        if (this.intervalId) {
            clearInterval(this.intervalId);
            this.intervalId = null;
        }
    },

    // Load timer data for a specific task
    loadTaskTimerData: async function(taskId) {
        try {
            const response = await fetch(`/api/tasks/${taskId}/timer`);
            const data = await response.json();

            if (response.ok) {
                const hasActiveTimer = data.active_timer !== null;
                let elapsedSeconds = 0;

                if (hasActiveTimer) {
                    // Use elapsed_seconds from server to avoid timezone issues
                    elapsedSeconds = data.active_timer.elapsed_seconds || 0;

                    // Calculate client start time by subtracting elapsed time
                    const clientStartTime = new Date(Date.now() - (elapsedSeconds * 1000));

                    // Update our local active timer reference
                    this.activeTimer = {
                        taskId: parseInt(taskId),
                        startTime: clientStartTime
                    };
                }

                // Get total time from task data
                const taskResponse = await fetch(`/api/tasks`);
                const tasks = await taskResponse.json();
                const task = tasks.find(t => t.id === parseInt(taskId));
                const totalSeconds = task ? task.total_time_seconds || 0 : 0;

                this.updateTaskUI(taskId, hasActiveTimer, totalSeconds, elapsedSeconds);
            }
        } catch (error) {
            console.error('Error loading timer data:', error);
        }
    },

    // Load all timer states from server and localStorage
    loadAllTimerStates: async function() {
        try {
            // First check for any active timer on server
            const activeResponse = await fetch('/api/time-entries/active');
            const activeData = await activeResponse.json();

            if (activeData.active_timer) {
                const taskId = activeData.active_timer.task_id;
                const elapsedSeconds = activeData.active_timer.elapsed_seconds || 0;

                // Calculate client start time by subtracting elapsed time
                const clientStartTime = new Date(Date.now() - (elapsedSeconds * 1000));

                this.activeTimer = {
                    taskId: taskId,
                    startTime: clientStartTime
                };

                this.saveActiveTimer(taskId, clientStartTime.toISOString());
                this.startLocalTimer();
            } else {
                // No active timer on server, clear any stale localStorage
                this.removeActiveTimer();
            }

            // Load timer data for all visible tasks
            const tasks = document.querySelectorAll('.task-list li');
            for (const task of tasks) {
                await this.loadTaskTimerData(task.id);
            }

        } catch (error) {
            console.error('Error loading timer states:', error);
        }
    }
};

// Function to add timer event listener to a task card
function addTimerListener(li) {
    const timerBtn = li.querySelector('.timer-btn');
    if (timerBtn) {
        timerBtn.addEventListener('click', async (e) => {
            e.preventDefault();
            e.stopPropagation();

            const taskId = timerBtn.dataset.taskId;
            const isActive = timerBtn.classList.contains('active');

            if (isActive) {
                await TimerManager.stopTimer(taskId);
            } else {
                await TimerManager.startTimer(taskId);
            }
        });
    }
}

// Function to load timer states on page load
function loadTimerStates() {
    TimerManager.loadAllTimerStates();
}

// Project management functions
function switchProject(projectId) {
    if (projectId && projectId !== window.currentProjectId.toString()) {
        window.location.href = `/projects/${projectId}`;
    }
}

function showAddProjectDialog() {
    document.getElementById('add-project-dialog').style.display = 'flex';
    document.getElementById('project-name').focus();
}

function hideAddProjectDialog() {
    document.getElementById('add-project-dialog').style.display = 'none';
    // Clear form
    document.getElementById('add-project-form').reset();
}

// Handle add project form submission
document.addEventListener('DOMContentLoaded', () => {
    const addProjectForm = document.getElementById('add-project-form');
    if (addProjectForm) {
        addProjectForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            const formData = new FormData(addProjectForm);
            const projectData = {
                name: formData.get('name'),
                description: formData.get('description') || ''
            };

            try {
                const response = await fetch('/api/projects', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(projectData)
                });

                if (response.ok) {
                    const result = await response.json();
                    // Redirect to the new project
                    window.location.href = `/projects/${result.project.id}`;
                } else {
                    const error = await response.json();
                    alert(`Error creating project: ${error.error}`);
                }
            } catch (error) {
                console.error('Error creating project:', error);
                alert('Error creating project. Please try again.');
            }
        });
    }

    // Close dialog when clicking overlay
    const dialogOverlay = document.getElementById('add-project-dialog');
    if (dialogOverlay) {
        dialogOverlay.addEventListener('click', (e) => {
            if (e.target === dialogOverlay) {
                hideAddProjectDialog();
            }
        });
    }

    // Close dialog with Escape key
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && dialogOverlay.style.display === 'flex') {
            hideAddProjectDialog();
        }
    });
});
