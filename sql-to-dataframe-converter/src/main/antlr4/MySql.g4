grammar MySql;

query
   : selectExpr fromExpr whereExpr? groupBy? orderByExpr? EOF;

orderByExpr: 'ORDER' 'BY' identifiers;

groupBy: 'GROUP' 'BY' identifiers;

whereExpr: 'WHERE' STRING;

fromExpr: 'FROM' identifiers;

selectExpr: 'SELECT' identifiers;

identifiers: IDENTIFIER ('.' IDENTIFIER)*;

STRING: ('\'' (~'\'')* '\'')+
   | ('"' (~'"')* '"')+
   ;

IDENTIFIER: [a-zA-Z_] [a-zA-Z_0-9]*;

WS: [ \t\r\n]+ -> skip;