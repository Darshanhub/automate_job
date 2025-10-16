"""Playwright executor for applying to jobs."""
import asyncio
from pathlib import Path
from typing import Optional
from datetime import datetime
from playwright.async_api import async_playwright, Page, Browser
from app.applier.gemini import GeminiComputerUse
from app.core.storage import get_storage_backend
from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)


class PlaywrightExecutor:
    """Execute job applications using Playwright and Gemini."""
    
    def __init__(self):
        self.gemini = GeminiComputerUse()
        self.storage = get_storage_backend()
        self.max_steps = 50
        self.step_delay = 1.0  # seconds between steps
    
    async def apply_to_job(
        self,
        job_id: str,
        apply_url: str,
        title: str,
        company: str,
        resume_path: Path,
        cover_letter_path: Optional[Path],
        profile: dict,
        dry_run: bool = False,
    ) -> tuple[bool, str, list[dict]]:
        """
        Execute job application.
        
        Args:
            job_id: Job ID
            apply_url: Application URL
            title: Job title
            company: Company name
            resume_path: Path to resume PDF
            cover_letter_path: Path to cover letter
            profile: User profile with resume facts
            dry_run: If True, stop before final submit
        
        Returns:
            Tuple of (success, proof_url, actions_log)
        """
        actions_log = []
        proof_url = ""
        
        # Create output directory
        output_dir = Path(f"artifacts/{job_id}")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        async with async_playwright() as p:
            # Launch browser with user data dir for cookies
            user_data_dir = Path(f"user_data_dirs/{company.lower().replace(' ', '_')}")
            user_data_dir.mkdir(parents=True, exist_ok=True)
            
            browser = await p.chromium.launch_persistent_context(
                user_data_dir=str(user_data_dir),
                headless=True,
                user_agent=settings.USER_AGENT,
                viewport={"width": 1280, "height": 720},
            )
            
            page = await browser.new_page()
            
            try:
                # Navigate to application page
                await page.goto(apply_url, wait_until="domcontentloaded", timeout=30000)
                await asyncio.sleep(2)  # Wait for dynamic content
                
                # Check if we hit a login/signup page
                if await self._detect_login_page(page):
                    logger.info("Login page detected, checking for credentials", job_id=job_id)
                    
                    # Check if we have credentials for this domain
                    domain = self._extract_domain(apply_url)
                    email = self._get_credential(domain, "email")
                    password = self._get_credential(domain, "password")
                    
                    if email and password:
                        logger.info("Credentials found, attempting login", domain=domain)
                        success = await self._handle_login(page, email, password)
                        if not success:
                            logger.warning("Login failed", job_id=job_id, domain=domain)
                            return False, "", [{"action": "login_failed", "domain": domain}]
                        
                        # Navigate to job page again after login
                        await page.goto(apply_url, wait_until="domcontentloaded", timeout=30000)
                        await asyncio.sleep(2)
                    else:
                        logger.warning("Login required but no credentials found", job_id=job_id, domain=domain)
                        return False, "", [{"action": "login_required", "domain": domain, "message": f"Please add {domain.upper()}_EMAIL and {domain.upper()}_PASSWORD to .env"}]
                
                step = 0
                goal = f"Apply to {title} at {company} using resume and cover letter. Answer questions truthfully from profile data."
                
                while step < self.max_steps:
                    # Check for CAPTCHA
                    if await self._detect_captcha(page):
                        logger.warning("CAPTCHA detected", job_id=job_id)
                        return False, "", actions_log
                    
                    # Capture screenshot
                    screenshot = await page.screenshot(full_page=False)
                    screenshot_path = output_dir / f"step-{step:03d}.png"
                    with open(screenshot_path, 'wb') as f:
                        f.write(screenshot)
                    
                    # Get actions from Gemini
                    plan = await self.gemini.plan_actions(
                        screenshot=screenshot,
                        goal=goal,
                        context={
                            "url": page.url,
                            "profile": profile,
                            "step": step,
                        },
                        previous_actions=actions_log,
                    )
                    
                    # Check if done
                    if plan.get("done"):
                        logger.info("Application complete", job_id=job_id, steps=step)
                        
                        # Capture final confirmation screenshot
                        final_screenshot = await page.screenshot(full_page=True)
                        final_path = output_dir / "confirmation.png"
                        with open(final_path, 'wb') as f:
                            f.write(final_screenshot)
                        
                        # Upload to storage
                        proof_url = await self.storage.upload_file(
                            final_path,
                            f"{job_id}/confirmation.png",
                        )
                        
                        break
                    
                    # Execute actions
                    for action in plan.get("actions", []):
                        # Check for final submit in dry run mode
                        if dry_run and self._is_submit_action(action):
                            logger.info("Dry run: stopping before submit", job_id=job_id)
                            return True, proof_url, actions_log
                        
                        success = await self._execute_action(
                            page,
                            action,
                            resume_path,
                            cover_letter_path,
                        )
                        
                        action["success"] = success
                        action["timestamp"] = datetime.utcnow().isoformat()
                        actions_log.append(action)
                        
                        await asyncio.sleep(self.step_delay)
                    
                    step += 1
                
                # Save actions log
                import json
                actions_path = output_dir / "actions.json"
                with open(actions_path, 'w') as f:
                    json.dump(actions_log, f, indent=2)
                
                # Upload actions log
                await self.storage.upload_file(
                    actions_path,
                    f"{job_id}/actions.json",
                )
                
                return True, proof_url, actions_log
            
            except Exception as e:
                logger.error("Application failed", job_id=job_id, error=str(e))
                return False, "", actions_log
            
            finally:
                await browser.close()
    
    async def _execute_action(
        self,
        page: Page,
        action: dict,
        resume_path: Path,
        cover_letter_path: Optional[Path],
    ) -> bool:
        """Execute a single action."""
        action_type = action.get("type")
        
        try:
            if action_type == "click":
                selector = action.get("selector")
                await page.click(selector, timeout=5000)
                logger.debug("Clicked", selector=selector)
            
            elif action_type == "type":
                selector = action.get("selector")
                text = action.get("text", "")
                await page.fill(selector, text, timeout=5000)
                logger.debug("Typed", selector=selector, text=text[:50])
            
            elif action_type == "select":
                selector = action.get("selector")
                value = action.get("value")
                await page.select_option(selector, value, timeout=5000)
                logger.debug("Selected", selector=selector, value=value)
            
            elif action_type == "upload":
                selector = action.get("selector")
                file = action.get("file", "resume.pdf")
                
                # Choose file to upload
                if "resume" in file.lower():
                    file_path = resume_path
                elif "cover" in file.lower() and cover_letter_path:
                    file_path = cover_letter_path
                else:
                    file_path = resume_path
                
                await page.set_input_files(selector, str(file_path), timeout=5000)
                logger.debug("Uploaded", selector=selector, file=file)
            
            elif action_type == "wait_for":
                selector = action.get("selector")
                timeout = action.get("timeout", 5000)
                await page.wait_for_selector(selector, timeout=timeout)
                logger.debug("Waited for", selector=selector)
            
            return True
        
        except Exception as e:
            logger.warning("Action failed", action=action, error=str(e))
            return False
    
    async def _detect_captcha(self, page: Page) -> bool:
        """Detect if page has CAPTCHA."""
        captcha_indicators = [
            "recaptcha",
            "hcaptcha",
            "captcha",
            "security check",
        ]
        
        content = await page.content()
        content_lower = content.lower()
        
        return any(indicator in content_lower for indicator in captcha_indicators)
    
    def _is_submit_action(self, action: dict) -> bool:
        """Check if action is a final submit."""
        action_type = action.get("type")
        if action_type != "click":
            return False
        
        description = action.get("description", "").lower()
        selector = action.get("selector", "").lower()
        
        submit_keywords = ["submit", "send application", "apply now", "confirm"]
        
        return any(kw in description or kw in selector for kw in submit_keywords)
    
    async def _detect_login_page(self, page: Page) -> bool:
        """Detect if current page is a login/signup page."""
        url = page.url.lower()
        content = await page.content()
        content_lower = content.lower()
        
        # Check URL
        login_url_indicators = ["login", "signin", "sign-in", "auth", "signup", "sign-up", "register"]
        if any(indicator in url for indicator in login_url_indicators):
            return True
        
        # Check page content for login forms
        login_content_indicators = [
            'type="password"',
            'name="password"',
            'id="password"',
            "sign in",
            "log in",
            "create account",
            "already have an account",
        ]
        
        return sum(1 for indicator in login_content_indicators if indicator in content_lower) >= 2
    
    def _extract_domain(self, url: str) -> str:
        """Extract domain name from URL (e.g., jobright.ai -> jobright)."""
        from urllib.parse import urlparse
        domain = urlparse(url).netloc
        # Remove www. and get first part before TLD
        domain = domain.replace('www.', '')
        domain = domain.split('.')[0]
        return domain
    
    def _get_credential(self, domain: str, cred_type: str) -> Optional[str]:
        """Get credential from environment variables."""
        import os
        key = f"{domain.upper()}_{cred_type.upper()}"
        return os.getenv(key)
    
    async def _handle_login(self, page: Page, email: str, password: str) -> bool:
        """Attempt to log in using provided credentials."""
        try:
            # Wait for page to load
            await asyncio.sleep(2)
            
            # Take initial screenshot for debugging
            try:
                await page.screenshot(path="artifacts/login_before.png")
                logger.info("Saved login page screenshot")
            except:
                pass
            
            # First, check if there's a "Sign in with Email" or similar button
            email_login_buttons = [
                'button:has-text("Sign in with Email")',
                'button:has-text("Email")',
                'button:has-text("Continue with Email")',
                'a:has-text("Sign in with Email")',
                'a:has-text("Email")',
            ]
            
            for selector in email_login_buttons:
                try:
                    button = await page.query_selector(selector)
                    if button and await button.is_visible():
                        logger.info("Clicking email login button", selector=selector)
                        await button.click()
                        await asyncio.sleep(2)
                        break
                except:
                    continue
            
            # Try to find email field with wait
            email_selectors = [
                'input[type="email"]',
                'input[name="email"]',
                'input[id*="email"]',
                'input[placeholder*="email" i]',
                'input[name="username"]',
            ]
            
            email_field = None
            for selector in email_selectors:
                try:
                    # Wait for field to be visible
                    email_field = await page.wait_for_selector(
                        selector,
                        state="visible",
                        timeout=5000
                    )
                    if email_field:
                        logger.info("Found email field", selector=selector)
                        break
                except:
                    continue
            
            if not email_field:
                logger.warning("Could not find email field after checking all selectors")
                await page.screenshot(path="artifacts/login_no_email_field.png")
                return False
            
            # Fill email
            await email_field.fill(email)
            await asyncio.sleep(0.5)
            
            # Try to find password field
            password_selectors = [
                'input[type="password"]',
                'input[name="password"]',
                'input[id*="password"]',
            ]
            
            password_field = None
            for selector in password_selectors:
                try:
                    password_field = await page.wait_for_selector(
                        selector,
                        state="visible",
                        timeout=5000
                    )
                    if password_field:
                        logger.info("Found password field", selector=selector)
                        break
                except:
                    continue
            
            if not password_field:
                logger.warning("Could not find password field")
                await page.screenshot(path="artifacts/login_no_password_field.png")
                return False
            
            # Fill password
            await password_field.fill(password)
            await asyncio.sleep(0.5)
            
            # Try to find and click submit button
            submit_selectors = [
                'button[type="submit"]',
                'button:has-text("Sign in")',
                'button:has-text("Log in")',
                'button:has-text("Login")',
                'button:has-text("Continue")',
                'input[type="submit"]',
            ]
            
            submit_button = None
            for selector in submit_selectors:
                try:
                    submit_button = await page.query_selector(selector)
                    if submit_button and await submit_button.is_visible():
                        logger.info("Found submit button", selector=selector)
                        break
                except:
                    continue
            
            if not submit_button:
                # Try pressing Enter
                logger.info("No submit button found, pressing Enter")
                await password_field.press("Enter")
            else:
                await submit_button.click()
            
            # Wait for navigation or redirect
            await asyncio.sleep(5)
            
            # Take screenshot after login attempt
            try:
                await page.screenshot(path="artifacts/login_after.png")
                logger.info("Saved post-login screenshot")
            except:
                pass
            
            # Check if login was successful (not on login page anymore)
            if not await self._detect_login_page(page):
                logger.info("Login successful")
                return True
            
            logger.warning("Still on login page after attempt")
            return False
            
        except Exception as e:
            logger.error("Login attempt failed", error=str(e))
            try:
                await page.screenshot(path="artifacts/login_error.png")
            except:
                pass
            return False
