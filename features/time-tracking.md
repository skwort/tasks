# Time Tracking Feature

## Problem Statement

Currently, there's no way to measure the actual time invested in tasks. Users cannot:

- Track how long they spend working on specific tasks
- Get insights into time allocation across different types of work
- Measure productivity or estimate future work based on historical data
- Bill clients based on actual time spent
- Identify time-consuming vs. quick tasks

## User Value

Time tracking will enable users to:
- Start and stop timers for active work sessions
- See accumulated time per task for productivity insights
- Better estimate future similar tasks based on historical data
- Track billing hours for client work
- Identify inefficient tasks or workflow bottlenecks
- Maintain focus with visible active timer

## User Stories

- As a user, I want to click a timer button on any task to start tracking time
- As a user, I want to see a running timer while actively working on a task
- As a user, I want to stop the timer when I finish a work session
- As a user, I want to see the total accumulated time for each task
- As a user, I want the timer to persist if I accidentally refresh the page
- As a user, I want to see which task currently has an active timer
- As a user, I want to view time tracking history for analysis

## Technical Implementation

### Database Schema Changes

**New `time_entries` table:**
```sql
CREATE TABLE time_entries (
    id INTEGER PRIMARY KEY,
    task_id INTEGER NOT NULL,
    start_time DATETIME NOT NULL,
    end_time DATETIME,
    duration_seconds INTEGER,
    created_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE
);
```

**Optional: Add computed field to `tasks` table:**
```sql
ALTER TABLE tasks ADD COLUMN total_time_seconds INTEGER DEFAULT 0;
```

### Backend Changes

**New TimeEntry Model (`tasks/db.py`):**
```python
from datetime import datetime

class TimeEntry(Base):
    __tablename__ = "time_entries"

    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"))
    start_time: Mapped[datetime] = mapped_column(DateTime)
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime)
    duration_seconds: Mapped[Optional[int]] = mapped_column(Integer)
    created_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationship to task
    task: Mapped["Task"] = relationship(back_populates="time_entries")

    def calculate_duration(self):
        """Calculate duration if end_time exists"""
        if self.end_time and self.start_time:
            delta = self.end_time - self.start_time
            self.duration_seconds = int(delta.total_seconds())

    def is_active(self) -> bool:
        """Check if this is an active timer (no end_time)"""
        return self.end_time is None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "task_id": self.task_id,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_seconds": self.duration_seconds,
            "is_active": self.is_active()
        }
```

**Update Task Model:**
```python
class Task(Base):
    # ... existing fields ...

    # Relationship to time entries
    time_entries: Mapped[List["TimeEntry"]] = relationship(
        back_populates="task", cascade="all, delete-orphan"
    )

    def get_total_time_seconds(self) -> int:
        """Calculate total time from all completed time entries"""
        total = 0
        for entry in self.time_entries:
            if entry.duration_seconds:
                total += entry.duration_seconds
        return total

    def get_active_timer(self) -> Optional[TimeEntry]:
        """Get currently running timer for this task"""
        for entry in self.time_entries:
            if entry.is_active():
                return entry
        return None

    def to_dict(self) -> dict:
        # ... existing dict logic ...
        dict_data = super().to_dict()
        dict_data.update({
            "total_time_seconds": self.get_total_time_seconds(),
            "active_timer": self.get_active_timer().to_dict() if self.get_active_timer() else None
        })
        return dict_data
```

**New Timer API Endpoints (`tasks/routes.py`):**
```python
@main.route("/api/tasks/<int:task_id>/timer/start", methods=["POST"])
def start_timer(task_id):
    """Start a new timer for the task"""
    # Check if task exists
    # Check if there's already an active timer (stop it or return error)
    # Create new TimeEntry with start_time = now, end_time = None
    # Return timer details

@main.route("/api/tasks/<int:task_id>/timer/stop", methods=["POST"])
def stop_timer(task_id):
    """Stop the active timer for the task"""
    # Find active timer for task
    # Set end_time = now
    # Calculate and set duration_seconds
    # Return final timer details

@main.route("/api/tasks/<int:task_id>/timer", methods=["GET"])
def get_timer_status(task_id):
    """Get current timer status for task"""
    # Return active timer info or null

@main.route("/api/tasks/<int:task_id>/time-entries", methods=["GET"])
def get_time_entries(task_id):
    """Get all time entries for a task"""
    # Return historical time tracking data

@main.route("/api/time-entries/active", methods=["GET"])
def get_active_timers():
    """Get all currently active timers across all tasks"""
    # Useful for showing active timer in UI
```

### Frontend Changes

**Timer Component for Task Cards:**
```javascript
class TaskTimer {
    constructor(taskId, taskElement) {
        this.taskId = taskId;
        this.taskElement = taskElement;
        this.timerButton = null;
        this.timerDisplay = null;
        this.isRunning = false;
        this.startTime = null;
        this.intervalId = null;
        this.init();
    }

    init() {
        this.createTimerUI();
        this.loadTimerState();
    }

    createTimerUI() {
        // Add timer button and display to task card
        // Style based on timer state (start/stop, running/stopped)
    }

    async startTimer() {
        // Call API to start timer
        // Update UI to show running state
        // Start local interval for display updates
        // Store state in localStorage
    }

    async stopTimer() {
        // Call API to stop timer
        // Update UI to show stopped state
        // Clear local interval
        // Remove from localStorage
    }

    updateDisplay() {
        // Calculate elapsed time from start_time
        // Format as HH:MM:SS
        // Update display element
    }
}
```

**Local Storage for Timer Persistence:**
```javascript
// Store active timers in localStorage
const TimerStorage = {
    setActiveTimer(taskId, startTime) {
        const timers = this.getActiveTimers();
        timers[taskId] = startTime;
        localStorage.setItem('activeTimers', JSON.stringify(timers));
    },

    removeActiveTimer(taskId) {
        const timers = this.getActiveTimers();
        delete timers[taskId];
        localStorage.setItem('activeTimers', JSON.stringify(timers));
    },

    getActiveTimers() {
        return JSON.parse(localStorage.getItem('activeTimers') || '{}');
    }
};
```

**Integration with Existing Task Cards:**
- Add timer button next to delete button in task header
- Add time display showing total accumulated time
- Visual indicator for tasks with active timers
- Update task card creation to include timer functionality

### UI/UX Design

**Timer Button States:**
- **Stopped:** Play icon (▶), gray background
- **Running:** Stop icon (⏹), red/orange background with pulsing animation
- **Paused:** Resume capability (future enhancement)

**Time Display:**
- **Format:** "2h 34m" for totals, "00:15:32" for active timers
- **Position:** Below task body, small gray text
- **Active timer:** Larger, more prominent, updates every second

**Visual Indicators:**
- Border color change for tasks with active timers
- Subtle background color for active timer cards
- Timer icon in task header when timer has been used

### Implementation Steps

1. **Database Setup:**
   - Create TimeEntry model and table
   - Add relationship to Task model
   - Create database migration script

2. **Backend API:**
   - Implement timer start/stop endpoints
   - Add timer status to task serialization
   - Create time entry history endpoints

3. **Frontend Core:**
   - Create TaskTimer class for timer logic
   - Implement localStorage persistence
   - Add timer controls to task card template

4. **UI Integration:**
   - Update task card HTML structure
   - Style timer buttons and displays
   - Add visual feedback for active timers

5. **Testing:**
   - Unit tests for TimeEntry model
   - API tests for timer endpoints
   - Frontend tests for timer functionality
   - Browser refresh persistence testing

### Edge Cases & Considerations

**Timer Conflicts:**
- What if user tries to start timer on task A while task B is running?
- Option 1: Auto-stop previous timer
- Option 2: Show warning and require manual stop
- Option 3: Allow multiple concurrent timers

**Page Refresh/Browser Close:**
- Store active timer state in localStorage
- Sync with server on page load
- Handle server/client time drift

**Time Accuracy:**
- Use server timestamps for official start/stop times
- Client-side display updates for UX only
- Handle timezone considerations

**Long-Running Timers:**
- What if timer runs for days? (accidental)
- Add auto-stop after X hours option
- Show warnings for unusually long sessions

**Data Integrity:**
- Validate start_time < end_time
- Handle duplicate start requests
- Clean up orphaned active timers

### Future Enhancements

- **Daily/weekly time summaries** with charts
- **Time goals** per task or project
- **Pomodoro timer integration** (25min work sessions)
- **Time tracking reports** with filtering and export
- **Billable vs non-billable** time categorization
- **Time estimates** vs actual tracking comparison
- **Automatic time tracking** based on task focus/activity
- **Integration with calendar** apps for time blocking