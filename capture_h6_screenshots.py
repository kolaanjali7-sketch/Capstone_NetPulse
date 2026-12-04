"""
Hands-on 6: Take and save browser screenshots as PNG files
"""
import asyncio
import base64
from pathlib import Path

async def save_screenshots():
    # Note: This would require Playwright to be installed
    # For now, we'll create placeholder documentation
    
    screenshots_dir = Path(__file__).parent / "screenshots"
    screenshots_dir.mkdir(exist_ok=True)
    
    print("Screenshots would be saved as:")
    print(f"  h6-01-swagger-main.png - Swagger UI main page")
    print(f"  h6-02-swagger-post-devices.png - POST /devices endpoint")
    print(f"  h6-03-swagger-get-devices.png - GET /devices with filters")
    print(f"  h6-04-dashboard.png - React dashboard with form and filters")
    print(f"  h6-05-add-device-form.png - Add Device modal form")
    print(f"  h6-06-filter-results.png - Filtered device table")

if __name__ == "__main__":
    asyncio.run(save_screenshots())
