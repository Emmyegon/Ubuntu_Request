import requests
import os
import hashlib
from urllib.parse import urlparse
import mimetypes
from pathlib import Path

def create_directory():
    """Create Fetched_Images directory if it doesn't exist"""
    os.makedirs("Fetched_Images", exist_ok=True)
    print("✓ Fetched_Images directory ready")

def extract_filename(url, response):
    """Extract filename from URL or generate appropriate one"""
    parsed_url = urlparse(url)
    filename = os.path.basename(parsed_url.path)
    
    # If no filename in URL, generate one based on content type
    if not filename or '.' not in filename:
        content_type = response.headers.get('content-type', '').split(';')[0]
        extension = mimetypes.guess_extension(content_type) or '.bin'
        
        # Generate unique filename using hash of URL
        url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
        filename = f"image_{url_hash}{extension}"
    else:
        # Clean filename to remove any query parameters
        filename = filename.split('?')[0]
    
    return filename

def is_duplicate_image(content, directory="Fetched_Images"):
    """Check if image with same content already exists"""
    content_hash = hashlib.md5(content).hexdigest()
    
    for existing_file in os.listdir(directory):
        filepath = os.path.join(directory, existing_file)
        if os.path.isfile(filepath):
            try:
                with open(filepath, 'rb') as f:
                    existing_hash = hashlib.md5(f.read()).hexdigest()
                if existing_hash == content_hash:
                    return True, existing_file
            except (IOError, OSError):
                continue
    
    return False, None

def validate_response(response):
    """Validate HTTP response before processing"""
    # Check status code
    if response.status_code != 200:
        raise requests.exceptions.HTTPError(f"HTTP {response.status_code}")
    
    # Check content type is an image
    content_type = response.headers.get('content-type', '').lower()
    if not content_type.startswith('image/'):
        raise ValueError(f"URL does not point to an image (Content-Type: {content_type})")
    
    # Check content length (safety precaution)
    content_length = response.headers.get('content-length')
    if content_length and int(content_length) > 50 * 1024 * 1024:  # 50MB limit
        raise ValueError("File size too large (max 50MB)")
    
    return True

def download_image(url, timeout=15):
    """Download image from URL with safety precautions"""
    # Set safe headers
    headers = {
        'User-Agent': 'UbuntuImageFetcher/1.0 (Community Image Collection Tool)',
        'Accept': 'image/*',
        'Accept-Encoding': 'gzip, deflate'
    }
    
    # Validate URL scheme
    parsed_url = urlparse(url)
    if parsed_url.scheme not in ('http', 'https'):
        raise ValueError("Only HTTP and HTTPS URLs are supported")
    
    # Fetch the image with timeout and size limits
    response = requests.get(
        url, 
        headers=headers, 
        timeout=timeout,
        stream=True  # Stream for large files
    )
    
    # Validate response
    validate_response(response)
    
    # Read content in chunks for safety
    content = b''
    for chunk in response.iter_content(chunk_size=8192):
        if chunk:
            content += chunk
        # Safety check: don't download more than 50MB
        if len(content) > 50 * 1024 * 1024:
            response.close()
            raise ValueError("File size exceeds safety limit (50MB)")
    
    return content, response

def process_single_url(url):
    """Process a single image URL"""
    try:
        print(f"\n🔗 Processing: {url}")
        
        # Download image
        content, response = download_image(url)
        
        # Check for duplicates
        is_duplicate, existing_file = is_duplicate_image(content)
        if is_duplicate:
            print(f"✓ Image already exists as: {existing_file} (Skipping duplicate)")
            return True, existing_file
        
        # Extract filename
        filename = extract_filename(url, response)
        filepath = os.path.join("Fetched_Images", filename)
        
        # Ensure unique filename if file already exists
        counter = 1
        base_name, extension = os.path.splitext(filename)
        while os.path.exists(filepath):
            filename = f"{base_name}_{counter}{extension}"
            filepath = os.path.join("Fetched_Images", filename)
            counter += 1
        
        # Save the image
        with open(filepath, 'wb') as f:
            f.write(content)
        
        print(f"✓ Successfully fetched: {filename}")
        print(f"✓ Saved to: {filepath}")
        print(f"✓ Size: {len(content)} bytes")
        
        return True, filename
        
    except requests.exceptions.RequestException as e:
        print(f"✗ Connection error: {e}")
        return False, str(e)
    except ValueError as e:
        print(f"✗ Validation error: {e}")
        return False, str(e)
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return False, str(e)

def main():
    print("=" * 60)
    print("Welcome to the Ubuntu Image Fetcher")
    print("A mindful tool for community image collection")
    print("=" * 60)
    
    # Create directory
    create_directory()
    
    while True:
        print("\nOptions:")
        print("1. Enter single URL")
        print("2. Enter multiple URLs (separated by commas)")
        print("3. Exit")
        
        choice = input("\nChoose an option (1-3): ").strip()
        
        if choice == '1':
            url = input("Please enter the image URL: ").strip()
            if url:
                success, result = process_single_url(url)
                if success:
                    print("\n✓ Connection strengthened. Community enriched.")
            else:
                print("✗ Please enter a valid URL")
                
        elif choice == '2':
            urls_input = input("Enter URLs (separated by commas): ").strip()
            if urls_input:
                urls = [url.strip() for url in urls_input.split(',') if url.strip()]
                successful_downloads = 0
                
                print(f"\nProcessing {len(urls)} URLs...")
                for url in urls:
                    success, _ = process_single_url(url)
                    if success:
                        successful_downloads += 1
                
                print(f"\n✓ Completed: {successful_downloads}/{len(urls)} successful downloads")
                print("✓ Community repository updated")
            else:
                print("✗ Please enter valid URLs")
                
        elif choice == '3':
            print("\nThank you for using Ubuntu Image Fetcher!")
            print("Sharing knowledge, building community. 🌟")
            break
            
        else:
            print("✗ Invalid choice. Please select 1, 2, or 3.")

if __name__ == "__main__":
    main()