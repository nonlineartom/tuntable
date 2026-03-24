RELATHED — a second turn
360° Product Viewer Deployment Guide
================================================

Your files:
  - sprite_sheet.jpg  (0.7 MB) — the sprite sheet image
  - viewer.html — the code to paste into Squarespace

Sprite sheet info:
  - 36 frames in a 6x6 grid
  - Each frame: 800x450 pixels

STEP-BY-STEP DEPLOYMENT TO SQUARESPACE:

1. UPLOAD THE SPRITE SHEET
   - Log into your Squarespace site
   - Go to any page, add an Image Block temporarily
   - Upload "sprite_sheet.jpg" via the image block
   - Right-click the uploaded image > "Copy Image Address" to get the URL
   - You can delete the temporary image block afterward

   Alternative: Upload via Design > Custom CSS > Manage Custom Files

2. EDIT THE CODE SNIPPET
   - Open "viewer.html" in a text editor
   - Find: PASTE_YOUR_IMAGE_URL_HERE
   - Replace it with the URL you copied in step 1

3. ADD TO YOUR PRODUCT PAGE
   - Edit your product page in Squarespace
   - Add a "Code Block" where you want the 360° viewer
   - Paste the entire contents of viewer.html into the code block
   - Make sure "Display Source" is UNCHECKED
   - Save and publish

4. TEST
   - Preview your page
   - You should see the product image
   - Click and drag (or hover) to rotate the product
   - Test on mobile too — touch drag should work

TROUBLESHOOTING:
  - Image not showing? Check that the URL is correct and accessible
  - Viewer too wide/narrow? Adjust the max-width in the first line of the code
  - Rotation feels too fast/slow? Change the "sensitivity" value in the script
    (higher = slower, lower = faster)
