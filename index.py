from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import json
import time
import re

class YCScraper:
    def __init__(self):
        # Setup Chrome options
        options = webdriver.ChromeOptions()
        options.add_argument('--headless')  # Run in background
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
        self.driver = webdriver.Chrome(options=options)
        self.wait = WebDriverWait(self.driver, 10)
        self.problems = []
        
    def get_company_links(self, page=1):
        """Get company links from the main companies page"""
        url = f"https://www.ycombinator.com/companies?page={page}"
        self.driver.get(url)
        time.sleep(3)  # Allow dynamic content to load
        
        try:
            # Wait for company cards to load
            companies = self.wait.until(
                EC.presence_of_all_elements_located((By.CSS_SELECTOR, "a[href*='/companies/']"))
            )
            
            # Extract unique company URLs
            links = []
            for company in companies:
                href = company.get_attribute('href')
                if href and '/companies/' in href and href.count('/') == 4:
                    links.append(href)
            
            return list(set(links))  # Remove duplicates
            
        except TimeoutException:
            print(f"Timeout loading page {page}")
            return []
    
    def extract_problem(self, url):
        """Extract problem description from a company page"""
        try:
            self.driver.get(url)
            time.sleep(2)
            
            problem_data = {
                'company_name': '',
                'problem': '',
                'url': url,
                'batch': '',
                'industry': ''
            }
            
            # Get company name
            try:
                name_elem = self.driver.find_element(By.TAG_NAME, "h1")
                problem_data['company_name'] = name_elem.text.strip()
            except:
                problem_data['company_name'] = url.split('/')[-1]
            
            # Get batch info
            try:
                batch_elem = self.driver.find_element(By.XPATH, "//*[contains(text(), 'W') or contains(text(), 'S') or contains(text(), 'X')][contains(text(), '2')]")
                problem_data['batch'] = batch_elem.text.strip()
            except:
                pass
            
            # Strategy 1: Look for "The Problem" section (common in Launch YC posts)
            try:
                # Look for headings containing "Problem"
                headings = self.driver.find_elements(By.XPATH, 
                    "//*[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'problem')]"
                )
                
                for heading in headings:
                    if heading.tag_name in ['h2', 'h3', 'h4', 'strong', 'b']:
                        # Get next sibling paragraphs
                        parent = heading.find_element(By.XPATH, "..")
                        next_elements = parent.find_elements(By.XPATH, "following-sibling::*")
                        
                        problem_text = []
                        for elem in next_elements[:3]:  # Check next 3 elements
                            if elem.tag_name == 'p':
                                problem_text.append(elem.text.strip())
                            elif elem.tag_name in ['h2', 'h3', 'h4']:
                                break
                        
                        if problem_text:
                            problem_data['problem'] = ' '.join(problem_text)
                            break
                            
            except Exception as e:
                print(f"Strategy 1 failed for {url}: {e}")
            
            # Strategy 2: Extract from meta description or main content
            if not problem_data['problem']:
                try:
                    meta = self.driver.find_element(By.XPATH, "//meta[@name='description']")
                    problem_data['problem'] = meta.get_attribute('content')
                except:
                    pass
            
            # Strategy 3: Get first few paragraphs of main content
            if not problem_data['problem']:
                try:
                    content = self.driver.find_element(By.CSS_SELECTOR, "main, article, .prose, .content")
                    paragraphs = content.find_elements(By.TAG_NAME, "p")
                    problem_text = [p.text.strip() for p in paragraphs[:3] if len(p.text.strip()) > 50]
                    problem_data['problem'] = ' '.join(problem_text)
                except:
                    pass
            
            # Strategy 4: Look for specific problem patterns in text
            if not problem_data['problem']:
                try:
                    body_text = self.driver.find_element(By.TAG_NAME, "body").text
                    # Look for patterns like "Problem:", "The problem is", "We solve"
                    patterns = [
                        r"(?i)the problem[:\s]+([^.]+(?:\.[^.]+){0,3})",
                        r"(?i)problem statement[:\s]+([^.]+(?:\.[^.]+){0,3})",
                        r"(?i)we['']?re solving[:\s]+([^.]+(?:\.[^.]+){0,3})",
                        r"(?i)challenge[:\s]+([^.]+(?:\.[^.]+){0,3})"
                    ]
                    
                    for pattern in patterns:
                        match = re.search(pattern, body_text)
                        if match:
                            problem_data['problem'] = match.group(1).strip()
                            break
                            
                except Exception as e:
                    print(f"Strategy 4 failed: {e}")
            
            return problem_data if problem_data['problem'] else None
            
        except Exception as e:
            print(f"Error processing {url}: {e}")
            return None
    
    def scrape(self, target_count=100):
        """Main scraping method"""
        page = 1
        collected = 0
        
        print(f"Starting scrape to collect {target_count} problems...")
        
        while collected < target_count:
            print(f"\nFetching page {page}...")
            company_links = self.get_company_links(page)
            
            if not company_links:
                print("No more companies found or blocked")
                break
            
            print(f"Found {len(company_links)} companies on page {page}")
            
            for link in company_links:
                if collected >= target_count:
                    break
                
                print(f"Processing {link}...")
                data = self.extract_problem(link)
                
                if data and data['problem'] and len(data['problem']) > 20:
                    self.problems.append(data)
                    collected += 1
                    print(f"✓ Collected {collected}/{target_count}: {data['company_name'][:50]}...")
                    
                    # Save progress every 10 items
                    if collected % 10 == 0:
                        self.save_progress()
                else:
                    print(f"✗ No problem found or too short")
                
                time.sleep(1.5)  # Be nice to the server
            
            page += 1
            time.sleep(2)
        
        self.save_progress()
        print(f"\nDone! Collected {len(self.problems)} problems.")
        
    def save_progress(self, filename='yc_problems.json'):
        """Save current progress to JSON"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.problems, f, indent=2, ensure_ascii=False)
        print(f"Saved {len(self.problems)} records to {filename}")
    
    def close(self):
        """Clean up"""
        self.driver.quit()

# Usage
if __name__ == "__main__":
    scraper = YCScraper()
    try:
        scraper.scrape(target_count=100)
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    finally:
        scraper.close()