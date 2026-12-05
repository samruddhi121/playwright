const { chromium } = require('playwright'); // Or '@playwright/test' based on setup

(async () => {
  const browser = await chromium.launch({ 
    headless: false, 
    
    // 1. Force the physical engine to start maximized on your monitor
    args: ["--start-maximized"],
    
    // 2. OPTIONAL: If your script doesn't automatically detect the path, 
    // you can uncomment the line below and paste your exact installed folder path:
    // executablePath: "C:\\Users\\YOUR_NAME\\AppData\\Local\\ms-playwright\\chromium-XXXX\\chrome-win\\chrome.exe"
  });
  
  // 3. Set viewport to null so Playwright doesn't force a small square canvas
  const context = await browser.newContext({ viewport: null });
  const page = await context.newPage();
  
  // 4. Input the webpage you want to test against
  await page.goto('http://dbtm-qa-admin.poweredsportstech.com/'); 
  
  // 5. This opens the Playwright Inspector UI so you can record code in maximum size
  await page.pause(); 
  
  await context.close();
  await browser.close();
})();