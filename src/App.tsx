import { useEffect } from 'react';
import Navbar from './components/Navbar';
import './App.css';

function App() {
  // Create animated background elements
  useEffect(() => {
    // Create dots
    const dotsContainer = document.querySelector('.dots-container');
    if (dotsContainer) {
      for (let i = 0; i < 8; i++) {
        const dot = document.createElement('div');
        dot.className = 'dot';
        dotsContainer.appendChild(dot);
      }
    }
    
    // Create floating shapes
    const bgAnimation = document.querySelector('.bg-animation');
    if (bgAnimation) {
      // Add grid pattern
      const grid = document.createElement('div');
      grid.className = 'grid-pattern';
      bgAnimation.appendChild(grid);
      
      // Add floating shapes
      const shape1 = document.createElement('div');
      shape1.className = 'floating-shape shape-1';
      const shape2 = document.createElement('div');
      shape2.className = 'floating-shape shape-2';
      const shape3 = document.createElement('div');
      shape3.className = 'floating-shape shape-3';
      
      bgAnimation.appendChild(shape1);
      bgAnimation.appendChild(shape2);
      bgAnimation.appendChild(shape3);
      
      // Add glow effect
      const glow = document.createElement('div');
      glow.className = 'glow';
      bgAnimation.appendChild(glow);
    }
  }, []);

  return (
    <div className="app" id="app-root">
      {/* Background animation elements */}
      <div className="bg-animation"></div>
      <div className="dots-container"></div>
      
      <Navbar />
      <main className="main-content">
        <div className="container">
          <h1>Welcome to IdeaGen</h1>
          <p className="subtitle">Your ultimate idea generation platform for students and early-stage startups</p>
          
          <div className="features-grid">
            <div className="feature-card">
              <div className="feature-icon">💡</div>
              <h3>Idea Vault</h3>
              <p>Explore a curated collection of innovative ideas and inspiration</p>
            </div>
            
            <div className="feature-card">
              <div className="feature-icon">✨</div>
              <h3>Idea Generator</h3>
              <p>Generate unique business ideas with our smart algorithm</p>
            </div>
            
            <div className="feature-card">
              <div className="feature-icon">🔖</div>
              <h3>Saved Ideas</h3>
              <p>Save and organize your favorite ideas for later</p>
            </div>
            
            <div className="feature-card">
              <div className="feature-icon">🗺️</div>
              <h3>Roadmaps</h3>
              <p>Plan your startup journey with our guided roadmaps</p>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;
