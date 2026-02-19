import { useState } from 'react';
import './Navbar.css';

const Navbar: React.FC = () => {
    const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

    return (
        <header className="navbar" id="main-navbar">
            <div className="navbar-inner">
                {/* Logo */}
                <a href="/" className="navbar-logo" id="navbar-logo">
                    <div className="logo-icon">💡</div>
                    <span className="logo-text">IdeaGen</span>
                </a>

                {/* Desktop Nav Links */}
                <nav className="navbar-links" id="desktop-nav">
                    <a href="#vault" className="nav-link">Idea Vault</a>
                    <a href="#generator" className="nav-link">Idea Generator</a>
                    <a href="#saved" className="nav-link">Saved</a>
                    <a href="#roadmaps" className="nav-link">Roadmaps</a>
                </nav>

                {/* Mobile Menu Button */}
                <button 
                    className={`mobile-menu-btn ${mobileMenuOpen ? 'open' : ''}`} 
                    onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
                    aria-label="Toggle menu"
                >
                    <div className="menu-icon">
                        <span></span>
                        <span></span>
                        <span></span>
                    </div>
                </button>
            </div>

            {/* Mobile Menu */}
            {mobileMenuOpen && (
                <div className="mobile-menu">
                    <a href="#vault" className="mobile-nav-link" onClick={() => setMobileMenuOpen(false)}>Idea Vault</a>
                    <a href="#generator" className="mobile-nav-link" onClick={() => setMobileMenuOpen(false)}>Idea Generator</a>
                    <a href="#saved" className="mobile-nav-link" onClick={() => setMobileMenuOpen(false)}>Saved</a>
                    <a href="#roadmaps" className="mobile-nav-link" onClick={() => setMobileMenuOpen(false)}>Roadmaps</a>
                </div>
            )}
        </header>
    );
};

export default Navbar;
