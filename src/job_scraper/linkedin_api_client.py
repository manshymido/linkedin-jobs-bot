"""LinkedIn API client for fetching jobs using authenticated requests."""

import requests
import json
import time
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class LinkedInAPIClient:
    """Client for LinkedIn's internal API endpoints."""
    
    def __init__(self, session_cookies: Dict[str, str] = None):
        """
        Initialize LinkedIn API client.
        
        Args:
            session_cookies: Dictionary of LinkedIn session cookies (from Selenium)
        """
        self.session = requests.Session()
        if session_cookies:
            self.session.cookies.update(session_cookies)
        
        # Set headers to mimic browser (LinkedIn's internal API requirements)
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/vnd.linkedin.normalized+json+2.1',
            'Accept-Language': 'en-US,en;q=0.9',
            'X-Li-Pem-Metadata': 'V=2.1',
            'X-Restli-Protocol-Version': '2.0.0',
            'Csrf-Token': '',  # Will be set from cookies
            'Referer': 'https://www.linkedin.com/jobs/'
        })
    
    def update_cookies(self, cookies: Dict[str, str]):
        """Update session cookies from Selenium session."""
        self.session.cookies.update(cookies)
        
        # Extract CSRF token from cookies if available
        if 'JSESSIONID' in cookies:
            # CSRF token is often in the JSESSIONID or li_at cookie
            csrf_token = cookies.get('JSESSIONID', '').replace('"', '')
            if csrf_token:
                self.session.headers['Csrf-Token'] = csrf_token
    
    def search_jobs(
        self,
        keywords: str,
        location: str = "United States",
        limit: int = 100
    ) -> List[Dict[str, any]]:
        """
        Search for jobs using LinkedIn's internal API.
        
        Args:
            keywords: Job search keywords
            location: Location for job search
            limit: Maximum number of jobs to return
        
        Returns:
            List of job dictionaries with Easy Apply status
        """
        jobs = []
        
        try:
            # LinkedIn's job search API endpoint (internal)
            # Using the Voyager API endpoint that LinkedIn's web app uses
            base_url = "https://www.linkedin.com/voyager/api/search/dash/clusters"
            
            # Construct search parameters in LinkedIn's expected format
            params = {
                'decorationId': 'com.linkedin.voyager.dash.deco.search.SearchClusterCollection-142',
                'keywords': keywords,
                'origin': 'GLOBAL_SEARCH_HEADER',
                'q': 'all',
                'queryContext': f'List(keywords->{keywords},resultType->JOBS)',
                'start': 0,
                'count': 25  # LinkedIn returns 25 jobs per request
            }
            
            # Alternative endpoint if the above doesn't work
            # base_url = "https://www.linkedin.com/voyager/api/graphql"
            
            # Make API requests with pagination
            start = 0
            while len(jobs) < limit:
                params['start'] = start
                
                try:
                    response = self.session.get(base_url, params=params, timeout=30)
                    
                    if response.status_code == 200:
                        data = response.json()
                        # Parse LinkedIn's response structure
                        job_results = self._parse_api_response(data)
                        
                        if not job_results:
                            break
                        
                        jobs.extend(job_results)
                        logger.info(f"Fetched {len(job_results)} jobs (total: {len(jobs)})")
                        
                        # Check if we've reached the limit or no more results
                        if len(job_results) < 25 or len(jobs) >= limit:
                            break
                        
                        start += 25
                        time.sleep(2)  # Rate limiting
                    else:
                        logger.warning(f"API request failed with status {response.status_code}")
                        break
                
                except Exception as e:
                    logger.error(f"Error fetching jobs from API: {e}")
                    break
            
            logger.info(f"Total jobs fetched via API: {len(jobs)}")
            return jobs[:limit]
        
        except Exception as e:
            logger.error(f"Error searching jobs via API: {e}")
            return []
    
    def _parse_api_response(self, data: Dict) -> List[Dict[str, any]]:
        """Parse LinkedIn API response to extract job data."""
        jobs = []
        
        try:
            # LinkedIn's API structure can vary - try multiple parsing strategies
            # Strategy 1: Check for 'elements' array
            elements = data.get('elements', [])
            if not elements:
                # Strategy 2: Check for 'data' -> 'searchDashClustersByAll' -> 'elements'
                if 'data' in data:
                    search_data = data.get('data', {})
                    if 'searchDashClustersByAll' in search_data:
                        elements = search_data['searchDashClustersByAll'].get('elements', [])
            
            # Strategy 3: Check for 'included' array (alternative structure)
            if not elements:
                elements = data.get('included', [])
            
            for element in elements:
                try:
                    # Try to find job data in various possible structures
                    job_result = None
                    job_id = None
                    
                    # Check for job entity
                    if 'entityResult' in element:
                        job_result = element.get('entityResult', {})
                    elif 'hitInfo' in element:
                        hit_info = element.get('hitInfo', {})
                        job_result = hit_info.get('com.linkedin.voyager.search.SearchJob', {})
                    elif element.get('$type') == 'com.linkedin.voyager.search.SearchJob':
                        job_result = element
                    
                    # Extract job ID from various possible fields
                    entity_urn = job_result.get('dashEntityUrn', '') if job_result else element.get('dashEntityUrn', '')
                    if entity_urn:
                        job_id = entity_urn.split(':')[-1] if ':' in entity_urn else entity_urn
                    
                    if job_result and job_id:
                        # Extract company name
                        company_name = ''
                        if 'companyDetails' in job_result:
                            company = job_result.get('companyDetails', {}).get('company', {})
                            company_name = company.get('name', '')
                        elif 'companyName' in job_result:
                            company_name = job_result.get('companyName', '')
                        
                        job_data = {
                            'job_id': job_id,
                            'title': job_result.get('title', ''),
                            'company': company_name,
                            'location': job_result.get('formattedLocation', '') or job_result.get('location', ''),
                            'url': f"https://www.linkedin.com/jobs/view/{job_id}",
                            'easy_apply': job_result.get('applyMethod', {}).get('easyApplyAvailable', False) if isinstance(job_result.get('applyMethod'), dict) else False,
                            'description': job_result.get('description', {}).get('text', '') if isinstance(job_result.get('description'), dict) else '',
                            'posted_date': job_result.get('listedAt', 0)
                        }
                        
                        if job_data['title']:  # Only add if we have essential data
                            jobs.append(job_data)
                
                except Exception as e:
                    logger.debug(f"Error parsing individual job element: {e}")
                    continue
        
        except Exception as e:
            logger.warning(f"Error parsing API response: {e}")
            # Log the structure for debugging
            logger.debug(f"API response keys: {list(data.keys())}")
        
        return jobs
    
    def filter_easy_apply_jobs(self, jobs: List[Dict[str, any]]) -> List[Dict[str, any]]:
        """
        Filter jobs to only include Easy Apply jobs.
        
        Args:
            jobs: List of job dictionaries
        
        Returns:
            Filtered list containing only Easy Apply jobs
        """
        easy_apply_jobs = [job for job in jobs if job.get('easy_apply', False)]
        logger.info(f"Filtered {len(easy_apply_jobs)} Easy Apply jobs from {len(jobs)} total jobs")
        return easy_apply_jobs

