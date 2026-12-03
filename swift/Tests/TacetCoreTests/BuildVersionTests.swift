import XCTest
@testable import TacetCore

// DRY-2067: a dev build must not read as the release it follows.
final class BuildVersionTests: XCTestCase {
    func testTheSourceVersionWins() {
        let info: [String: Any] = ["TacetVersion": "0.1.4-6-g6bac170", "CFBundleShortVersionString": "0.1.4"]
        XCTAssertEqual(BuildVersion.describe(info), "0.1.4-6-g6bac170")
    }

    func testABundleWithoutOneSaysSo() {
        XCTAssertEqual(BuildVersion.describe(["CFBundleShortVersionString": "0.1.4"]),
                       "0.1.4 (no source version recorded)")
    }

    func testOutsideABundleItIsUnknown() {
        XCTAssertEqual(BuildVersion.describe(nil), "unknown (not running from Tacet.app)")
        XCTAssertEqual(BuildVersion.describe(["TacetVersion": ""]), "unknown (not running from Tacet.app)")
    }
}
