plugins {
    kotlin("jvm") version "2.4.20"
}

group = "Unknown"
version = "1.0-SNAPSHOT"

repositories {
    mavenCentral()
}

dependencies {
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.11.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-jdk8:1.11.0")
    implementation("net.java.dev.jna:jna:5.17.0")
    implementation("net.java.dev.jna:jna-platform:5.17.0")
    testImplementation(kotlin("test"))
    testRuntimeOnly("org.junit.platform:junit-platform-launcher:1.10.1")
}

kotlin {
    jvmToolchain(26)
}

tasks.test {
    useJUnitPlatform()
}


tasks.register("writeMemoryClasspath") {
    dependsOn("classes")

    doLast {
        val classpath = sourceSets.main.get()
            .runtimeClasspath.asPath

        val output = layout.buildDirectory
            .file("memory-classpath.txt")
            .get()
            .asFile

        output.parentFile.mkdirs()
        output.writeText(classpath)

        // Expose the same toolchain to the PowerShell launchers; do not depend on PATH.
        val launcher = javaToolchains.launcherFor {
            languageVersion.set(JavaLanguageVersion.of(26))
        }.get()
        layout.buildDirectory.file("java-executable.txt").get().asFile
            .writeText(launcher.executablePath.asFile.absolutePath)

        println("Classpath saved to: ${output.absolutePath}")
    }
}
