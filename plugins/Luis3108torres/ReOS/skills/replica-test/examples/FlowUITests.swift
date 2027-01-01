import XCTest

final class FlowUITests: XCTestCase {
    @MainActor
    func testIncrementAndReset() {
        let app = XCUIApplication()
        app.launch()
        XCTAssertTrue(app.staticTexts["Pontos: 0"].waitForExistence(timeout: 8))
        app.buttons["Somar"].tap()
        XCTAssertTrue(app.staticTexts["Pontos: 1"].waitForExistence(timeout: 4))
        app.buttons["Zerar"].tap()
        XCTAssertTrue(app.staticTexts["Pontos: 0"].waitForExistence(timeout: 4))
    }
}
