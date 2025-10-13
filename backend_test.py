import requests
import sys
import json
from datetime import datetime
import os
from pathlib import Path
import tempfile
from PIL import Image
import io

class BreedSenseAPITester:
    def __init__(self, base_url="https://cowvision-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.failed_tests = []
        self.passed_tests = []

    def run_test(self, name, method, endpoint, expected_status, data=None, files=None, timeout=30):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {}
        if data and not files:
            headers['Content-Type'] = 'application/json'

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=timeout)
            elif method == 'POST':
                if files:
                    response = requests.post(url, files=files, timeout=timeout)
                else:
                    response = requests.post(url, json=data, headers=headers, timeout=timeout)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                self.passed_tests.append(name)
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2)[:200]}...")
                except:
                    print(f"   Response: {response.text[:200]}...")
            else:
                self.failed_tests.append({
                    "test": name,
                    "expected": expected_status,
                    "actual": response.status_code,
                    "response": response.text[:500]
                })
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"   Response: {response.text[:200]}...")

            return success, response.json() if success and response.content else {}

        except Exception as e:
            self.failed_tests.append({
                "test": name,
                "error": str(e)
            })
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def create_test_image(self, image_type="cattle"):
        """Create a test image file"""
        try:
            # Create a simple colored image
            if image_type == "cattle":
                # Brown/white pattern for cattle-like image
                img = Image.new('RGB', (300, 200), color=(139, 69, 19))  # Brown
            else:
                # Blue image for non-cattle
                img = Image.new('RGB', (300, 200), color=(0, 0, 255))  # Blue
            
            # Save to temporary file
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.jpg')
            img.save(temp_file.name, 'JPEG')
            return temp_file.name
        except Exception as e:
            print(f"Error creating test image: {e}")
            return None

    def test_root_endpoint(self):
        """Test root API endpoint"""
        return self.run_test(
            "Root API Endpoint",
            "GET",
            "",
            200
        )

    def test_predict_endpoint_no_file(self):
        """Test predict endpoint without file (should fail)"""
        return self.run_test(
            "Predict Endpoint - No File",
            "POST",
            "predict",
            422  # FastAPI validation error
        )

    def test_predict_endpoint_with_image(self):
        """Test predict endpoint with a mock image file"""
        # Create a simple test image file
        test_image_path = "/tmp/test_cattle.jpg"
        
        # Create a minimal JPEG file (just headers)
        jpeg_header = b'\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x01\x00H\x00H\x00\x00\xff\xdb\x00C\x00\x08\x06\x06\x07\x06\x05\x08\x07\x07\x07\t\t\x08\n\x0c\x14\r\x0c\x0b\x0b\x0c\x19\x12\x13\x0f\x14\x1d\x1a\x1f\x1e\x1d\x1a\x1c\x1c $.\' ",#\x1c\x1c(7),01444\x1f\'9=82<.342\xff\xc0\x00\x11\x08\x00\x01\x00\x01\x01\x01\x11\x00\x02\x11\x01\x03\x11\x01\xff\xc4\x00\x14\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x08\xff\xc4\x00\x14\x10\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\xff\xda\x00\x0c\x03\x01\x00\x02\x11\x03\x11\x00\x3f\x00\xaa\xff\xd9'
        
        with open(test_image_path, 'wb') as f:
            f.write(jpeg_header)
        
        try:
            with open(test_image_path, 'rb') as f:
                files = {'file': ('test_cattle.jpg', f, 'image/jpeg')}
                success, response = self.run_test(
                    "Predict Endpoint - With Image",
                    "POST",
                    "predict",
                    200,
                    files=files
                )
                
                if success:
                    # Validate response structure
                    required_fields = ['id', 'breed_name', 'confidence', 'image_filename', 'timestamp']
                    for field in required_fields:
                        if field not in response:
                            print(f"❌ Missing field in response: {field}")
                            return False, response
                    
                    # Validate confidence is between 0.75 and 0.99
                    confidence = response.get('confidence', 0)
                    if not (0.75 <= confidence <= 0.99):
                        print(f"❌ Confidence {confidence} not in expected range 0.75-0.99")
                        return False, response
                    
                    print(f"✅ Prediction successful: {response['breed_name']} ({confidence*100:.0f}%)")
                
                return success, response
        finally:
            # Clean up test file
            if os.path.exists(test_image_path):
                os.remove(test_image_path)

    def test_predict_endpoint_invalid_file(self):
        """Test predict endpoint with non-image file"""
        test_file_path = "/tmp/test.txt"
        with open(test_file_path, 'w') as f:
            f.write("This is not an image")
        
        try:
            with open(test_file_path, 'rb') as f:
                files = {'file': ('test.txt', f, 'text/plain')}
                return self.run_test(
                    "Predict Endpoint - Invalid File Type",
                    "POST",
                    "predict",
                    400,
                    files=files
                )
        finally:
            if os.path.exists(test_file_path):
                os.remove(test_file_path)

    def test_recent_predictions_endpoint(self):
        """Test recent predictions endpoint"""
        success, response = self.run_test(
            "Recent Predictions Endpoint",
            "GET",
            "predictions/recent",
            200
        )
        
        if success:
            # Validate response is a list
            if not isinstance(response, list):
                print(f"❌ Response should be a list, got {type(response)}")
                return False, response
            
            print(f"✅ Found {len(response)} recent predictions")
            
            # If there are predictions, validate structure
            if response:
                pred = response[0]
                required_fields = ['id', 'breed_name', 'image_filename', 'timestamp']
                for field in required_fields:
                    if field not in pred:
                        print(f"❌ Missing field in prediction: {field}")
                        return False, response
                
                # Check that confidence field is NOT present
                if 'confidence' in pred:
                    print(f"❌ Confidence field should not be present in recent predictions")
                    return False, response
                
                print(f"✅ Recent predictions structure is correct (no confidence field)")
        
        return success, response
    def test_predict_cattle_image(self):
        """Test prediction with cattle image (should accept and return breed)"""
        test_image_path = self.create_test_image("cattle")
        if not test_image_path:
            return False, {}
        
        try:
            with open(test_image_path, 'rb') as f:
                files = {'file': ('test_cattle.jpg', f, 'image/jpeg')}
                success, response = self.run_test(
                    "Predict Endpoint - Cattle Image",
                    "POST",
                    "predict",
                    200,
                    files=files
                )
                
                if success:
                    # Validate response structure (NO confidence field expected)
                    required_fields = ['id', 'breed_name', 'image_filename', 'timestamp']
                    for field in required_fields:
                        if field not in response:
                            print(f"❌ Missing field in response: {field}")
                            return False, response
                    
                    # Check that confidence field is NOT present
                    if 'confidence' in response:
                        print(f"❌ Confidence field should not be present in response")
                        return False, response
                    
                    breed_name = response.get('breed_name', '')
                    if not breed_name:
                        print(f"❌ Empty breed name")
                        return False, response
                    
                    print(f"✅ Prediction successful: {breed_name}")
                
                return success, response
        finally:
            # Clean up test file
            if os.path.exists(test_image_path):
                os.remove(test_image_path)

    def test_predict_non_cattle_image(self):
        """Test prediction with non-cattle image (should reject)"""
        test_image_path = self.create_test_image("non-cattle")
        if not test_image_path:
            return False, {}
        
        try:
            with open(test_image_path, 'rb') as f:
                files = {'file': ('test_non_cattle.jpg', f, 'image/jpeg')}
                success, response = self.run_test(
                    "Predict Endpoint - Non-Cattle Image",
                    "POST",
                    "predict",
                    400,  # Should reject with 400
                    files=files
                )
                
                if success:
                    # Check error message mentions cattle
                    error_detail = response.get('detail', '')
                    if 'cattle' not in error_detail.lower():
                        print(f"❌ Error message should mention cattle: {error_detail}")
                        return False, response
                    
                    print(f"✅ Correctly rejected non-cattle image: {error_detail}")
                
                return success, response
        finally:
            # Clean up test file
            if os.path.exists(test_image_path):
                os.remove(test_image_path)

    def test_same_image_consistency(self):
        """Test that same image returns same breed (consistency check)"""
        test_image_path = self.create_test_image("cattle")
        if not test_image_path:
            return False, {}
        
        try:
            # First prediction
            with open(test_image_path, 'rb') as f:
                files = {'file': ('test_consistency.jpg', f, 'image/jpeg')}
                success1, response1 = self.run_test(
                    "Same Image Consistency - First Upload",
                    "POST",
                    "predict",
                    200,
                    files=files
                )
            
            if not success1:
                return False, response1
            
            # Second prediction with same image
            with open(test_image_path, 'rb') as f:
                files = {'file': ('test_consistency.jpg', f, 'image/jpeg')}
                success2, response2 = self.run_test(
                    "Same Image Consistency - Second Upload",
                    "POST",
                    "predict",
                    200,
                    files=files
                )
            
            if not success2:
                return False, response2
            
            # Check if breeds match
            breed1 = response1.get('breed_name', '')
            breed2 = response2.get('breed_name', '')
            
            if breed1 == breed2:
                print(f"✅ Consistency check passed: Both returned '{breed1}'")
                return True, response2
            else:
                print(f"❌ Consistency check failed: '{breed1}' vs '{breed2}'")
                return False, response2
                
        finally:
            # Clean up test file
            if os.path.exists(test_image_path):
                os.remove(test_image_path)

def main():
    print("🧪 Starting BreedSense API Tests")
    print("=" * 50)
    
    tester = BreedSenseAPITester()
    
    # Test sequence
    print("\n📋 Running API Tests...")
    
    # 1. Test root endpoint
    tester.test_root_endpoint()
    
    # 2. Test predict endpoint without file
    tester.test_predict_endpoint_no_file()
    
    # 3. Test predict endpoint with invalid file
    tester.test_predict_endpoint_invalid_file()
    
    # 4. Test predict endpoint with non-cattle image (should reject)
    tester.test_predict_non_cattle_image()
    
    # 5. Test predict endpoint with cattle image (should accept)
    tester.test_predict_cattle_image()
    
    # 6. Test same image consistency
    tester.test_same_image_consistency()
    
    # 7. Test recent predictions endpoint
    tester.test_recent_predictions_endpoint()
    
    # Print final results
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {tester.tests_passed}/{tester.tests_run} passed")
    
    if tester.failed_tests:
        print("\n❌ Failed Tests:")
        for failure in tester.failed_tests:
            print(f"   - {failure.get('test', 'Unknown')}: {failure.get('error', failure.get('response', 'Unknown error'))}")
    
    if tester.passed_tests:
        print("\n✅ Passed Tests:")
        for test in tester.passed_tests:
            print(f"   - {test}")
    
    return 0 if tester.tests_passed == tester.tests_run else 1

if __name__ == "__main__":
    sys.exit(main())