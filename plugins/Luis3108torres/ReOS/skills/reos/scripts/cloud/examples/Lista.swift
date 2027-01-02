import SwiftUI
@main struct Lista: App {
    @State private var done = false
    var body: some Scene {
        WindowGroup {
            NavigationStack {
                List {
                    Section("Hoje") {
                        Text("Regar as plantas")
                        Text(done ? "Tarefa concluida" : "Tarefa pendente")
                            .foregroundStyle(done ? Color.green : Color.orange)
                        Button(done ? "Desfazer" : "Concluir") { done.toggle() }
                    }
                }.navigationTitle("Lembretes")
            }
        }
    }
}
