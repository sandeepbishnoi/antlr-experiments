package com.sql2dfconverter.parser
package com.sql2dfconverter.parser

class SqlToDataframeVisitor {
  override def visitQuery(ctx: MySqlParser.QueryCont4ext): String = {
    val select = visit(ctx.selectExpr())
    val from = visit(ctx.fromExpr())
    val where = Option(ctx.whereExpr()).map(visit).getOrElse("")
    val orderBy = Option(ctx.orderBy()).map(visit).getOrElse("")
    s"$from$select$where$orderBy"
  }

  override def visitSelectExpr(ctx: MySqlParser.SelectExprContext): String = {
    val columns = ctx.identifiers().identifier().asScala.map(_.getText).map(col => s""" "$col """).mkString(", ")
    s".select($columns)"
  }

  override def visitFromExpr(ctx: MySqlParser.FromExprContext): String = {
    val tableName = ctx.identifier().IDENTIFIER().asScala.map(_.getText).mkString(".")
    s"""val df = spark.read.table("$tableName")"""
  }

  override def visitWhereExpr(ctx: MySqlParser.WhereExprContext): String = {
    val condition = ctx.STRING().getText()
    val cleanedCondition = condition.substring(1, condition.length -1)
    s".filter($cleanedCondition)"
  }

}
