//! Frozen backend-independent syntax and source diagnostic data.

use serde::{Deserialize, Serialize};

/// One-based original Unicode code-point coordinates.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct Position {
    pub line: usize,
    pub column: usize,
}

/// Half-open original source range.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct Span {
    pub start: Position,
    pub end: Position,
}

/// Secondary labeled source range.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct RelatedSpan {
    pub label: String,
    pub span: Span,
}

/// An error value, including the exact reference wording and source ranges.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct Diagnostic {
    pub message: String,
    pub line: usize,
    pub column: usize,
    pub suggestion: String,
    pub end_line: Option<usize>,
    pub end_column: Option<usize>,
    pub related: Vec<RelatedSpan>,
}

impl Diagnostic {
    /// Construct a diagnostic at a point without an end range.
    pub fn new(message: impl Into<String>, position: Position, suggestion: impl Into<String>) -> Self {
        Self { message: message.into(), line: position.line, column: position.column,
            suggestion: suggestion.into(), end_line: None, end_column: None, related: Vec::new() }
    }

    /// Anchor the diagnostic to a full half-open span.
    pub fn at_span(mut self, span: Option<Span>) -> Self {
        if let Some(span) = span {
            self.line = span.start.line;
            self.column = span.start.column;
            self.end_line = Some(span.end.line);
            self.end_column = Some(span.end.column);
        }
        self
    }
}

impl std::fmt::Display for Diagnostic {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{}:{}: {}", self.line, self.column, self.message)
    }
}
impl std::error::Error for Diagnostic {}

/// Lexical token category; token offsets count code points.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum TokenKind { Number, Name, Operator, Eof }

/// A normalized spelling retaining the original source range and spacing.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct Token {
    pub kind: TokenKind,
    pub text: String,
    pub position: Position,
    pub start: usize,
    pub end: usize,
    pub space_before: bool,
}

/// Closed syntax tree. Tags and fields match the reference dataclasses exactly.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(tag = "type")]
pub enum Node {
    Number { text: String, position: Position, span: Option<Span> },
    Name { name: String, position: Position, span: Option<Span> },
    Group { operand: Box<Node>, position: Position, span: Option<Span> },
    Negative { operand: Box<Node>, position: Position, span: Option<Span> },
    Binary { operator: String, left: Box<Node>, right: Box<Node>, position: Position, span: Option<Span> },
    Call { name: String, arguments: Vec<Node>, primes: usize, argument_source: String, position: Position, span: Option<Span> },
    FunctionReference { name: String, primes: usize, position: Position, span: Option<Span> },
    OperationExpr { operation: Box<Node>, position: Position, span: Option<Span> },
    Binding { target: Box<Node>, expression: Box<Node> },
    Substitute { expression: Box<Node>, bindings: Vec<Node>, position: Position, span: Option<Span> },
    ListLiteral { elements: Vec<Node>, position: Position, span: Option<Span> },
    Index { base: Box<Node>, indices: Vec<Node>, position: Position, span: Option<Span> },
    Empty,
    Evaluate { expression: Box<Node> },
    ValueDefinition { target: Box<Node>, expression: Box<Node> },
    FunctionDefinition { target: Box<Node>, parameters: Vec<Node>, body: Box<Node> },
    Bounds { lower: Box<Node>, upper: Box<Node> },
    Integral { expression: Box<Node>, variable: Box<Node>, bounds: Option<Box<Node>> },
    Derivative { expression: Box<Node>, variable: Box<Node> },
    Limit { expression: Box<Node>, variable: Box<Node>, point: Box<Node> },
    Transform { operation: String, expression: Box<Node> },
    Summation { expression: Box<Node>, variable: Box<Node>, bounds: Box<Node> },
    Solve { left: Box<Node>, right: Box<Node>, variable: Option<Box<Node>>, position: Position },
}

/// Expression role in the closed syntax tree.
pub type Expr = Node;
/// Statement role in the closed syntax tree.
pub type Statement = Node;
/// Calculus or transformation role in the closed syntax tree.
pub type Operation = Node;
