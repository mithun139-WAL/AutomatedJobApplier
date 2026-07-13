import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import React from "react";
import { Button } from "../button";
import { Card, CardTitle, CardContent } from "../card";
import { Badge } from "../badge";
import { EmptyState } from "../empty-state";
import { LoadingSkeleton } from "../loading-skeleton";

describe("Button", () => {
  it("renders with text", () => {
    render(<Button>Click me</Button>);
    expect(screen.getByText("Click me")).toBeInTheDocument();
  });

  it("calls onClick when clicked", () => {
    const onClick = vi.fn();
    render(<Button onClick={onClick}>Click</Button>);
    fireEvent.click(screen.getByText("Click"));
    expect(onClick).toHaveBeenCalledOnce();
  });

  it("applies variant classes", () => {
    const { container } = render(<Button variant="primary">Primary</Button>);
    expect(container.firstChild).toHaveClass("bg-primary");
  });
});

describe("Card", () => {
  it("renders children", () => {
    render(<Card><CardTitle>Title</CardTitle><CardContent>Content</CardContent></Card>);
    expect(screen.getByText("Title")).toBeInTheDocument();
    expect(screen.getByText("Content")).toBeInTheDocument();
  });
});

describe("Badge", () => {
  it("renders text", () => {
    render(<Badge>New</Badge>);
    expect(screen.getByText("New")).toBeInTheDocument();
  });

  it("applies variant classes", () => {
    const { container } = render(<Badge variant="success">Success</Badge>);
    expect(container.firstChild).toHaveClass("text-success");
  });
});

describe("EmptyState", () => {
  it("renders title and description", () => {
    render(<EmptyState title="Empty" description="Nothing here" />);
    expect(screen.getByText("Empty")).toBeInTheDocument();
    expect(screen.getByText("Nothing here")).toBeInTheDocument();
  });

  it("renders action button when provided", () => {
    const onClick = vi.fn();
    render(<EmptyState title="Empty" description="Nothing" action={{ label: "Create", onClick }} />);
    const btn = screen.getByText("Create");
    expect(btn).toBeInTheDocument();
    fireEvent.click(btn);
    expect(onClick).toHaveBeenCalledOnce();
  });
});

describe("LoadingSkeleton", () => {
  it("renders with default lines", () => {
    const { container } = render(<LoadingSkeleton />);
    expect(container.querySelectorAll(".animate-pulse").length).toBe(4);
  });

  it("renders card variant", () => {
    const { container } = render(<LoadingSkeleton variant="card" />);
    expect(container.querySelectorAll(".animate-pulse").length).toBeGreaterThan(0);
  });
});
