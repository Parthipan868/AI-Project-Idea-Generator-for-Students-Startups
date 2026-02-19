from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException, NoSuchElementException
import json
import time
import re
import random
from datetime import datetime
from urllib.parse import urljoin

class CodeCraftersScraper:
    def __init__(self):
        self.base_url = "https://app.codecrafters.io"
        self.catalog_url = "https://app.codecrafters.io/catalog"
        self.problems = []
        self.processed_stages = set()
        self.session_restarts = 0
        self.max_restarts = 5
        self._init_driver()
    
    def _init_driver(self):
        """Initialize WebDriver with anti-detection measures"""
        try:
            if hasattr(self, 'driver'):
                try:
                    self.driver.quit()
                except:
                    pass
                time.sleep(2)
            
            options = webdriver.ChromeOptions()
            options.add_argument('--headless')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-gpu')
            options.add_argument('--disable-extensions')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_argument('--window-size=1920,1080')
            options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
            
            # Memory optimization
            options.add_argument('--js-flags=--max-old-space-size=512')
            options.add_argument('--disable-images')
            
            self.driver = webdriver.Chrome(options=options)
            self.driver.set_page_load_timeout(20)
            self.wait = WebDriverWait(self.driver, 10)
            self.session_restarts += 1
            print(f"✓ Browser initialized (restart #{self.session_restarts})")
            
        except Exception as e:
            print(f"Driver init failed: {e}")
            raise
    
    def _safe_get(self, url, retries=2):
        """Safe navigation with retry logic"""
        for attempt in range(retries):
            try:
                self.driver.get(url)
                return True
            except WebDriverException as e:
                if "invalid session" in str(e).lower():
                    print("Session invalid, restarting...")
                    self._init_driver()
                    if attempt < retries - 1:
                        continue
                print(f"Failed to load {url}: {e}")
                return False
        return False
    
    def get_challenge_links(self):
        """Extract all challenge URLs from the catalog page"""
        if not self._safe_get(self.catalog_url):
            return []
        
        time.sleep(3)
        challenges = []
        
        try:
            # Look for challenge cards/links
            # CodeCrafters challenges are usually in cards with links like /courses/redis/overview
            links = self.driver.find_elements(By.CSS_SELECTOR, "a[href*='/courses/']")
            
            for link in links:
                href = link.get_attribute('href')
                if href and '/courses/' in href and '/overview' in href:
                    # Normalize to overview page
                    clean_url = href.split('?')[0]
                    if clean_url not in [c['url'] for c in challenges]:
                        # Try to get challenge name
                        try:
                            name_elem = link.find_element(By.XPATH, ".//h3 | .//h2 | .//div[contains(@class, 'title')]")
                            name = name_elem.text.strip()
                        except:
                            name = clean_url.split('/')[-2].replace('-', ' ').title()
                        
                        challenges.append({
                            'name': name,
                            'url': clean_url,
                            'slug': clean_url.split('/')[-2]
                        })
            
            print(f"Found {len(challenges)} challenges")
            return challenges
            
        except Exception as e:
            print(f"Error getting challenges: {e}")
            return []
    
    def extract_challenge_stages(self, challenge_url, challenge_name):
        """Extract all stages/problem statements from a challenge"""
        if not self._safe_get(challenge_url):
            return []
        
        time.sleep(2)
        stages = []
        
        try:
            # Look for stage list/accordion on the overview page
            # CodeCrafters usually lists stages with expandable sections
            
            # Strategy 1: Look for stage links or buttons
            stage_elements = self.driver.find_elements(By.CSS_SELECTOR, 
                "[data-testid*='stage'], .stage-item, [class*='stage'], details, summary"
            )
            
            if not stage_elements:
                # Strategy 2: Look for headings that might be stages
                stage_elements = self.driver.find_elements(By.XPATH, 
                    "//h3[contains(text(), 'Stage') or contains(text(), 'Step') or contains(text(), 'Phase')]"
                )
            
            print(f"  Found {len(stage_elements)} potential stages in {challenge_name}")
            
            for i, elem in enumerate(stage_elements[:20]):  # Limit to first 20 stages
                try:
                    # Try to expand if it's a details/summary element
                    if elem.tag_name == 'summary' or 'expand' in elem.get_attribute('class'):
                        self.driver.execute_script("arguments[0].click();", elem)
                        time.sleep(0.5)
                    
                    # Extract stage info
                    stage_text = elem.text.strip()
                    if not stage_text:
                        continue
                    
                    # Look for problem description nearby
                    problem_desc = ""
                    try:
                        # Try to find next sibling or parent content
                        parent = elem.find_element(By.XPATH, "..")
                        next_elems = parent.find_elements(By.XPATH, "following-sibling::*")
                        for ne in next_elems[:2]:
                            if len(ne.text.strip()) > 20:
                                problem_desc = ne.text.strip()
                                break
                    except:
                        pass
                    
                    if not problem_desc:
                        problem_desc = stage_text
                    
                    stage_data = {
                        'challenge_name': challenge_name,
                        'challenge_url': challenge_url,
                        'stage_number': i + 1,
                        'stage_title': stage_text.split('\n')[0][:100],
                        'problem_statement': problem_desc,
                        'source': 'codecrafters',
                        'scraped_at': datetime.now().isoformat()
                    }
                    
                    stage_key = f"{challenge_url}_{i}"
                    if stage_key not in self.processed_stages:
                        self.processed_stages.add(stage_key)
                        stages.append(stage_data)
                        
                except Exception as e:
                    continue
            
            # If no stages found via DOM, try to get from page text
            if not stages:
                page_text = self.driver.find_element(By.TAG_NAME, "body").text
                # Look for stage patterns
                stage_pattern = r"(Stage \d+[:.])([^\n]+)(?:\n([^\n]+))?"
                matches = re.findall(stage_pattern, page_text[:5000])
                
                for i, match in enumerate(matches[:10]):
                    stage_data = {
                        'challenge_name': challenge_name,
                        'challenge_url': challenge_url,
                        'stage_number': i + 1,
                        'stage_title': match[1].strip(),
                        'problem_statement': match[2].strip() if len(match) > 2 else match[1].strip(),
                        'source': 'codecrafters',
                        'scraped_at': datetime.now().isoformat()
                    }
                    stages.append(stage_data)
            
            return stages
            
        except Exception as e:
            print(f"  Error extracting stages: {e}")
            return []
    
    def scrape_catalog_directly(self):
        """Alternative: Scrape the catalog page for all challenge descriptions"""
        if not self._safe_get(self.catalog_url):
            return []
        
        time.sleep(3)
        problems = []
        
        try:
            # Get all challenge cards
            cards = self.driver.find_elements(By.CSS_SELECTOR, 
                "a[href*='/courses/'], div[data-testid*='challenge'], article, .challenge-card"
            )
            
            print(f"Found {len(cards)} challenge cards")
            
            for card in cards:
                try:
                    # Extract challenge name
                    try:
                        name = card.find_element(By.TAG_NAME, "h3").text
                    except:
                        try:
                            name = card.find_element(By.TAG_NAME, "h2").text
                        except:
                            name = card.text.split('\n')[0]
                    
                    # Extract description
                    try:
                        desc = card.find_element(By.TAG_NAME, "p").text
                    except:
                        desc = card.text
                    
                    # Get URL
                    try:
                        url = card.get_attribute('href')
                    except:
                        url = self.catalog_url
                    
                    if name and desc:
                        problem_data = {
                            'challenge_name': name,
                            'challenge_url': url,
                            'stage_number': 1,
                            'stage_title': 'Overview',
                            'problem_statement': desc,
                            'full_description': card.text,
                            'source': 'codecrafters',
                            'scraped_at': datetime.now().isoformat()
                        }
                        problems.append(problem_data)
                        
                except Exception as e:
                    continue
            
            return problems
            
        except Exception as e:
            print(f"Error scraping catalog: {e}")
            return []
    
    def scrape_individual_challenge(self, slug):
        """Scrape a specific challenge by slug (e.g., 'redis', 'git', 'sqlite')"""
        url = f"{self.base_url}/courses/{slug}/overview"
        
        if not self._safe_get(url):
            return []
        
        time.sleep(2)
        problems = []
        
        try:
            # Get challenge title
            try:
                title = self.driver.find_element(By.TAG_NAME, "h1").text
            except:
                title = slug.replace('-', ' ').title()
            
            # Get main description
            try:
                desc = self.driver.find_element(By.CSS_SELECTOR, 
                    "p.text-lg, .description, [data-testid='description']"
                ).text
            except:
                desc = ""
            
            # Get all stage elements
            stage_selectors = [
                "details summary",
                "[data-testid='stage']",
                ".stage-header",
                "h3",
                ".prose h3"
            ]
            
            stages = []
            for selector in stage_selectors:
                stages = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if stages:
                    break
            
            print(f"  Found {len(stages)} stages in {title}")
            
            for i, stage in enumerate(stages[:15]):
                try:
                    stage_title = stage.text.strip()
                    if not stage_title or len(stage_title) < 5:
                        continue
                    
                    # Try to expand and get content
                    try:
                        self.driver.execute_script("arguments[0].scrollIntoView();", stage)
                        stage.click()
                        time.sleep(0.3)
                    except:
                        pass
                    
                    # Get stage content
                    try:
                        parent = stage.find_element(By.XPATH, "..")
                        content = parent.text.replace(stage_title, '').strip()
                    except:
                        content = stage_title
                    
                    problem_data = {
                        'challenge_name': title,
                        'challenge_url': url,
                        'stage_number': i + 1,
                        'stage_title': stage_title,
                        'problem_statement': content[:500],
                        'source': 'codecrafters',
                        'scraped_at': datetime.now().isoformat()
                    }
                    problems.append(problem_data)
                    
                except Exception as e:
                    continue
            
            # If no stages found, add overview as single problem
            if not problems and desc:
                problems.append({
                    'challenge_name': title,
                    'challenge_url': url,
                    'stage_number': 1,
                    'stage_title': 'Challenge Overview',
                    'problem_statement': desc,
                    'source': 'codecrafters',
                    'scraped_at': datetime.now().isoformat()
                })
            
            return problems
            
        except Exception as e:
            print(f"Error scraping {slug}: {e}")
            return []
    
    def scrape_all(self, target_count=100):
        """Main scraping method"""
        print("Starting CodeCrafters scraper...")
        
        # Known CodeCrafters challenges
        known_challenges = [
            'redis', 'git', 'sqlite', 'shell', 'grep', 'bittorrent', 
            'http-server', 'dns-server', 'kafka', 'interpreter',
            'claude-code', 'react', 'docker'
        ]
        
        all_problems = []
        
        # Try catalog first
        print("\nTrying catalog page...")
        catalog_problems = self.scrape_catalog_directly()
        all_problems.extend(catalog_problems)
        print(f"Collected {len(all_problems)} from catalog")
        
        # Scrape individual known challenges
        print(f"\nScraping {len(known_challenges)} known challenges...")
        for slug in known_challenges:
            if len(all_problems) >= target_count:
                break
            
            print(f"\nScraping: {slug}")
            problems = self.scrape_individual_challenge(slug)
            all_problems.extend(problems)
            print(f"Total collected: {len(all_problems)}")
            
            # Save progress every 20 items
            if len(all_problems) % 20 == 0:
                self.save_progress(all_problems)
            
            time.sleep(random.uniform(2, 4))
        
        # Remove duplicates
        unique_problems = []
        seen = set()
        for p in all_problems:
            key = f"{p['challenge_name']}_{p['stage_title']}"
            if key not in seen:
                seen.add(key)
                unique_problems.append(p)
        
        self.problems = unique_problems[:target_count]
        self.save_progress(self.problems)
        
        print(f"\n✓ Done! Collected {len(self.problems)} unique problem statements")
        return self.problems
    
    def save_progress(self, data, filename='codecrafters_problems.json'):
        """Save to JSON"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"💾 Saved {len(data)} records to {filename}")
        except Exception as e:
            print(f"Save error: {e}")
    
    def close(self):
        """Cleanup"""
        try:
            self.driver.quit()
        except:
            pass

# Usage
if __name__ == "__main__":
    scraper = CodeCraftersScraper()
    try:
        results = scraper.scrape_all(target_count=100)
        
        # Print sample
        print("\n" + "="*50)
        print("SAMPLE PROBLEMS:")
        print("="*50)
        for i, prob in enumerate(results[:5], 1):
            print(f"\n{i}. {prob['challenge_name']} - {prob['stage_title']}")
            print(f"   {prob['problem_statement'][:150]}...")
            
    except KeyboardInterrupt:
        print("\nStopped by user")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        scraper.close()