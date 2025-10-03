"""
Animal Rescue Network - API Test Suite
Comprehensive testing script for all endpoints
"""
import requests
import json
from datetime import datetime

# Configuration
API_BASE = "http://127.0.0.1:8000"  # Change port if needed

class AnimalRescueAPITester:
    def __init__(self, base_url=API_BASE):
        self.base_url = base_url
        self.test_results = []

    def log_test(self, test_name, success, response_data=None, error=None):
        """Log test results"""
        result = {
            "test": test_name,
            "success": success,
            "timestamp": datetime.now().isoformat(),
            "data": response_data,
            "error": str(error) if error else None
        }
        self.test_results.append(result)

        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name}")
        if error:
            print(f"   Error: {error}")
        elif response_data:
            print(f"   Response: {json.dumps(response_data, indent=2)[:200]}...")
        print()

    def test_root_endpoint(self):
        """Test the root API endpoint"""
        try:
            response = requests.get(f"{self.base_url}/")
            data = response.json()
            success = response.status_code == 200 and data.get("success") == True
            self.log_test("Root Endpoint", success, data)
            return success
        except Exception as e:
            self.log_test("Root Endpoint", False, error=e)
            return False

    def test_health_check(self):
        """Test health check endpoint"""
        try:
            response = requests.get(f"{self.base_url}/health")
            data = response.json()
            success = response.status_code == 200 and data.get("status") == "healthy"
            self.log_test("Health Check", success, data)
            return success
        except Exception as e:
            self.log_test("Health Check", False, error=e)
            return False

    def test_create_sample_data(self):
        """Create sample data for testing"""
        try:
            response = requests.post(f"{self.base_url}/demo/create-sample-data")
            data = response.json()
            success = response.status_code == 200 and data.get("success") == True
            self.log_test("Create Sample Data", success, data)
            return success
        except Exception as e:
            self.log_test("Create Sample Data", False, error=e)
            return False

    def test_create_user(self):
        """Test user registration"""
        try:
            user_data = {
                "name": "Test Rescuer",
                "email": "test@rescuer.com",
                "phone": "+1555000001",
                "role": "rescuer",
                "location": "Test City",
                "password": "testpass123"
            }

            response = requests.post(f"{self.base_url}/users", json=user_data)
            data = response.json()
            success = response.status_code == 200 and data.get("success") == True
            self.log_test("Create User", success, data)
            return data.get("data", {}).get("user_id") if success else None
        except Exception as e:
            self.log_test("Create User", False, error=e)
            return None

    def test_get_users(self):
        """Test getting all users"""
        try:
            response = requests.get(f"{self.base_url}/users")
            data = response.json()
            success = response.status_code == 200 and data.get("success") == True
            self.log_test("Get Users", success, data)
            return success
        except Exception as e:
            self.log_test("Get Users", False, error=e)
            return False

    def test_create_alert(self):
        """Test creating an alert"""
        try:
            alert_data = {
                "reporter_name": "Emergency Reporter",
                "animal_type": "dog",
                "condition": "Injured",
                "location": "Test Park",
                "latitude": 40.7580,
                "longitude": -73.9855,
                "description": "Dog needs immediate medical attention"
            }

            response = requests.post(f"{self.base_url}/alerts", json=alert_data)
            data = response.json()
            success = response.status_code == 200 and data.get("success") == True
            self.log_test("Create Alert", success, data)
            return data.get("data", {}).get("alert_id") if success else None
        except Exception as e:
            self.log_test("Create Alert", False, error=e)
            return None

    def test_get_alerts(self):
        """Test getting all alerts"""
        try:
            response = requests.get(f"{self.base_url}/alerts")
            data = response.json()
            success = response.status_code == 200 and data.get("success") == True
            self.log_test("Get Alerts", success, data)
            return success
        except Exception as e:
            self.log_test("Get Alerts", False, error=e)
            return False

    def test_nearby_alerts(self):
        """Test nearby alerts functionality"""
        try:
            # Test coordinates near NYC
            params = {
                "lat": 40.7580,
                "lon": -73.9855,
                "radius_km": 10
            }

            response = requests.get(f"{self.base_url}/alerts/nearby", params=params)
            data = response.json()
            success = response.status_code == 200 and data.get("success") == True
            self.log_test("Nearby Alerts", success, data)
            return success
        except Exception as e:
            self.log_test("Nearby Alerts", False, error=e)
            return False

    def test_accept_alert(self, alert_id):
        """Test accepting an alert"""
        if not alert_id:
            self.log_test("Accept Alert", False, error="No alert ID provided")
            return False

        try:
            response = requests.put(f"{self.base_url}/alerts/{alert_id}/accept")
            data = response.json()
            success = response.status_code == 200 and data.get("success") == True
            self.log_test("Accept Alert", success, data)
            return success
        except Exception as e:
            self.log_test("Accept Alert", False, error=e)
            return False

    def test_resolve_alert(self, alert_id):
        """Test resolving an alert"""
        if not alert_id:
            self.log_test("Resolve Alert", False, error="No alert ID provided")
            return False

        try:
            params = {"resolution_notes": "Animal successfully rescued and treated"}
            response = requests.put(f"{self.base_url}/alerts/{alert_id}/resolve", params=params)
            data = response.json()
            success = response.status_code == 200 and data.get("success") == True
            self.log_test("Resolve Alert", success, data)
            return success
        except Exception as e:
            self.log_test("Resolve Alert", False, error=e)
            return False

    def test_platform_stats(self):
        """Test platform statistics"""
        try:
            response = requests.get(f"{self.base_url}/stats")
            data = response.json()
            success = response.status_code == 200 and data.get("success") == True
            self.log_test("Platform Stats", success, data)
            return success
        except Exception as e:
            self.log_test("Platform Stats", False, error=e)
            return False

    def test_detailed_stats(self):
        """Test detailed statistics"""
        try:
            response = requests.get(f"{self.base_url}/stats/detailed")
            data = response.json()
            success = response.status_code == 200 and data.get("success") == True
            self.log_test("Detailed Stats", success, data)
            return success
        except Exception as e:
            self.log_test("Detailed Stats", False, error=e)
            return False

    def run_all_tests(self):
        """Run comprehensive test suite"""
        print("🐾 Animal Rescue Network API - Comprehensive Test Suite")
        print("=" * 60)
        print()

        # Basic connectivity tests
        print("📡 Testing Basic Connectivity...")
        self.test_root_endpoint()
        self.test_health_check()

        # Data setup
        print("🔧 Setting Up Test Data...")
        self.test_create_sample_data()

        # User management tests
        print("👥 Testing User Management...")
        user_id = self.test_create_user()
        self.test_get_users()

        # Alert management tests
        print("🚨 Testing Alert Management...")
        alert_id = self.test_create_alert()
        self.test_get_alerts()
        self.test_nearby_alerts()

        # Alert workflow tests
        print("🔄 Testing Alert Workflow...")
        self.test_accept_alert(alert_id)
        self.test_resolve_alert(alert_id)

        # Analytics tests
        print("📊 Testing Analytics...")
        self.test_platform_stats()
        self.test_detailed_stats()

        # Summary
        print("📋 Test Summary")
        print("=" * 60)

        total_tests = len(self.test_results)
        passed_tests = len([t for t in self.test_results if t["success"]])
        failed_tests = total_tests - passed_tests

        print(f"Total Tests: {total_tests}")
        print(f"✅ Passed: {passed_tests}")
        print(f"❌ Failed: {failed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")

        if failed_tests > 0:
            print("\n❌ Failed Tests:")
            for test in self.test_results:
                if not test["success"]:
                    print(f"   - {test['test']}: {test['error']}")

        return passed_tests == total_tests

def main():
    """Run the test suite"""
    tester = AnimalRescueAPITester()

    print("Starting Animal Rescue Network API Tests...")
    print(f"Target API: {API_BASE}")
    print()

    try:
        success = tester.run_all_tests()

        if success:
            print("\n🎉 All tests passed! Your API is working perfectly!")
        else:
            print("\n⚠️  Some tests failed. Check the errors above.")

    except KeyboardInterrupt:
        print("\n\n⏹️  Tests interrupted by user.")
    except Exception as e:
        print(f"\n💥 Test suite encountered an error: {e}")

if __name__ == "__main__":
    main()
