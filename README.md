# SpaceBall
A physics video game demonstrating Newton's second law, conservation of momentum, and Newtonian gravitation.
Space-themed mini-golf.
## Instructions
### Installation
**Python version $\geq$ 3.13.1 required.**

In project directory:
Create & Activate virtual environment
```bash
python3 -m venv venv
source venv/bin/activate
```
Install Dependencies
```bash
pip3 install -r requirements.txt
```
Command to run game
```bash
python3 main.py
```
### How to Play
There are 3 levels in the game. Each one more difficult than the last. 

The objective of each level is to get the ball in the hole in the least amount of strokes, all while avoiding the obstacles.

Hover your mouse over the ball, click, hold, drag to aim, then release to hit the ball. The longer the red line, the stronger the shot.

In golf, 0 points or even negative points is a preferred score. A positive score is not ideal. 

Score System:
- Each level has a par (number of strokes to get 0 points) in the top left of the screen. 
- At the end of each level, your score for that level will be added to your overall score.

## Physics
### Newton's Second Law
As the ball is in motion, it collects all forces acting on it, then calculates acceleration through $F=ma$.
The acceleration changes the ball's velocity, and the velocity changes the ball's position every frame.
### Conservation of Momentum
When the ball hits a wall, the game finds the wall surface direction and reflects the ball's velocity, similar to how a ball bounces.
The damping value causes the ball to lose some energy, so it is not perfectly elastic.
### Newtonian Gravitation
The planets pull the ball towards them. The closer the ball gets to a planet, the stronger the gravitational force
becomes because the force depends on $\frac{1}{distance^2}$
