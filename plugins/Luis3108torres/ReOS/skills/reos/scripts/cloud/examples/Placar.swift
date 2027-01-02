import SwiftUI
@main struct Placar: App {
    @State private var points = 0
    var body: some Scene {
        WindowGroup {
            VStack(spacing: 26) {
                Text("Placar").font(.title)
                Text("Pontos: \(points)").font(.largeTitle.bold()).monospacedDigit()
                Button("Somar") { points += 1 }.buttonStyle(.borderedProminent)
                Button("Zerar") { points = 0 }.buttonStyle(.bordered)
            }.tint(.indigo)
        }
    }
}
