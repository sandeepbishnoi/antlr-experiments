ThisBuild / version := "0.1.0-SNAPSHOT"

ThisBuild / scalaVersion := "3.3.5"

lazy val root = (project in file("."))
  .settings(
    name := "sql-to-dataframe-converter",
    idePackagePrefix := Some("com.sql2dfconverter.parser")
  )

enablePlugins(Antlr4Plugin)

antlr4Settings

libraryDependencies ++ Seq(
  "org.antlr" % "antlr4-runtime" % "4.9.3"
)

antlr4Version := "4.9.3"

antlr4SourceDirectory := (Compile / sourceDirectory).value / "antlr4"

Compile / sourceGenerators += Def.task {
  (Compile / antlr4Generate).value
}.taskValue