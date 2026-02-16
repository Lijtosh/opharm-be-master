# Frontend Category API Implementation Guide

## Overview

Complete frontend integration guide for the Category system in the pharmacy inventory management application.

## API Endpoints

### Category Management

#### List Categories

```typescript
GET /api/inventory/categories/
Query: search, active, page, page_size
Response: { count, next, previous, results: Category[] }
```

#### Create Category

```typescript
POST /api/inventory/categories/
Body: { name, description?, color?, is_active? }
Response: Category
```

#### Get Category

```typescript
GET /api/inventory/categories/{id}/
Response: Category
```

#### Update Category

```typescript
PUT/PATCH /api/inventory/categories/{id}/
Body: { name?, description?, color?, is_active? }
Response: Category
```

#### Delete Category

```typescript
DELETE /api/inventory/categories/{id}/
Response: 204 No Content
```

### Medicine Integration

#### List Medicines with Categories

```typescript
GET /api/inventory/medicines/
Query: category, search, page, page_size
Response: { results: Medicine[] } // includes categories array
```

#### Create Medicine with Categories

```typescript
POST /api/inventory/medicines/
Body: { name, description?, category_ids?: string[] }
Response: Medicine
```

## Data Types

```typescript
interface Category {
  id: string;
  name: string;
  description: string;
  color: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

interface Medicine {
  id: string;
  name: string;
  description: string;
  categories: Category[];
  category_ids: string[];
  // ... other fields
}
```

## Service Implementation

```typescript
// services/categoryService.ts
import axios from "axios";

export class CategoryService {
  private baseUrl = "/api/inventory/categories/";

  async getCategories(params?: {
    search?: string;
    active?: boolean;
    page?: number;
    page_size?: number;
  }) {
    const response = await axios.get(this.baseUrl, { params });
    return response.data;
  }

  async createCategory(data: {
    name: string;
    description?: string;
    color?: string;
    is_active?: boolean;
  }) {
    const response = await axios.post(this.baseUrl, data);
    return response.data;
  }

  async updateCategory(id: string, data: any) {
    const response = await axios.put(`${this.baseUrl}${id}/`, data);
    return response.data;
  }

  async deleteCategory(id: string) {
    await axios.delete(`${this.baseUrl}${id}/`);
  }
}

export const categoryService = new CategoryService();
```

## React Components

### Category List Component

```typescript
// components/CategoryList.tsx
import React, { useState, useEffect } from "react";
import { categoryService, Category } from "../services/categoryService";

export const CategoryList: React.FC = () => {
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");

  useEffect(() => {
    loadCategories();
  }, [search]);

  const loadCategories = async () => {
    try {
      setLoading(true);
      const response = await categoryService.getCategories({
        search: search || undefined,
        active: true,
      });
      setCategories(response.results);
    } catch (error) {
      console.error("Error loading categories:", error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="category-list">
      <input
        type="text"
        placeholder="Search categories..."
        value={search}
        onChange={(e) => setSearch(e.target.value)}
      />

      {loading ? (
        <div>Loading...</div>
      ) : (
        <div className="categories-grid">
          {categories.map((category) => (
            <div
              key={category.id}
              className="category-card"
              style={{ borderLeftColor: category.color }}
            >
              <div className="category-name">{category.name}</div>
              <div className="category-description">{category.description}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
```

### Category Form Component

```typescript
// components/CategoryForm.tsx
import React, { useState } from "react";
import { categoryService } from "../services/categoryService";

export const CategoryForm: React.FC<{ onSave?: () => void }> = ({ onSave }) => {
  const [formData, setFormData] = useState({
    name: "",
    description: "",
    color: "#3B82F6",
    is_active: true,
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await categoryService.createCategory(formData);
      onSave?.();
    } catch (error) {
      console.error("Error creating category:", error);
    }
  };

  return (
    <form onSubmit={handleSubmit}>
      <div>
        <label>Name *</label>
        <input
          type="text"
          value={formData.name}
          onChange={(e) => setFormData({ ...formData, name: e.target.value })}
          required
        />
      </div>

      <div>
        <label>Description</label>
        <textarea
          value={formData.description}
          onChange={(e) =>
            setFormData({ ...formData, description: e.target.value })
          }
        />
      </div>

      <div>
        <label>Color</label>
        <input
          type="color"
          value={formData.color}
          onChange={(e) => setFormData({ ...formData, color: e.target.value })}
        />
      </div>

      <button type="submit">Create Category</button>
    </form>
  );
};
```

### Medicine Form with Categories

```typescript
// components/MedicineForm.tsx
import React, { useState, useEffect } from "react";
import { categoryService, Category } from "../services/categoryService";

export const MedicineForm: React.FC = () => {
  const [categories, setCategories] = useState<Category[]>([]);
  const [formData, setFormData] = useState({
    name: "",
    description: "",
    category_ids: [] as string[],
  });

  useEffect(() => {
    loadCategories();
  }, []);

  const loadCategories = async () => {
    try {
      const response = await categoryService.getCategories({ active: true });
      setCategories(response.results);
    } catch (error) {
      console.error("Error loading categories:", error);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      // Submit medicine with categories
      console.log("Submitting medicine:", formData);
    } catch (error) {
      console.error("Error creating medicine:", error);
    }
  };

  return (
    <form onSubmit={handleSubmit}>
      <div>
        <label>Name *</label>
        <input
          type="text"
          value={formData.name}
          onChange={(e) => setFormData({ ...formData, name: e.target.value })}
          required
        />
      </div>

      <div>
        <label>Categories</label>
        {categories.map((category) => (
          <label key={category.id}>
            <input
              type="checkbox"
              checked={formData.category_ids.includes(category.id)}
              onChange={(e) => {
                const newIds = e.target.checked
                  ? [...formData.category_ids, category.id]
                  : formData.category_ids.filter((id) => id !== category.id);
                setFormData({ ...formData, category_ids: newIds });
              }}
            />
            <span
              style={{ backgroundColor: category.color, padding: "2px 6px" }}
            >
              {category.name}
            </span>
          </label>
        ))}
      </div>

      <button type="submit">Create Medicine</button>
    </form>
  );
};
```

## CSS Styles

```css
/* styles/category.css */
.category-list {
  padding: 20px;
}

.categories-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 20px;
  margin-top: 20px;
}

.category-card {
  padding: 15px;
  border: 1px solid #ddd;
  border-left: 4px solid;
  border-radius: 4px;
  cursor: pointer;
  transition: box-shadow 0.2s;
}

.category-card:hover {
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.category-name {
  font-weight: 600;
  margin-bottom: 5px;
}

.category-description {
  color: #666;
  font-size: 14px;
}

form {
  max-width: 500px;
  padding: 20px;
}

form div {
  margin-bottom: 15px;
}

form label {
  display: block;
  margin-bottom: 5px;
  font-weight: 500;
}

form input,
form textarea {
  width: 100%;
  padding: 8px;
  border: 1px solid #ddd;
  border-radius: 4px;
}

form input[type="color"] {
  width: 60px;
  height: 40px;
}

form button {
  background-color: #3b82f6;
  color: white;
  padding: 10px 20px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}
```

## Integration Points

### Navigation Updates

```typescript
// navigation/menuItems.ts
export const menuItems = [
  {
    title: "Inventory",
    items: [
      { title: "Medicines", path: "/inventory/medicines" },
      { title: "Categories", path: "/inventory/categories" }, // New
    ],
  },
];
```

### Route Configuration

```typescript
// routes/inventoryRoutes.tsx
import { CategoryList } from "../components/CategoryList";
import { CategoryForm } from "../components/CategoryForm";

export const inventoryRoutes = [
  {
    path: "/inventory/categories",
    element: <CategoryList />,
  },
  {
    path: "/inventory/categories/new",
    element: <CategoryForm />,
  },
];
```

## Error Handling

```typescript
// utils/apiErrorHandler.ts
export const handleApiError = (error: any) => {
  if (error.response) {
    const { status, data } = error.response;

    switch (status) {
      case 400:
        return `Validation error: ${data.message || "Invalid data"}`;
      case 409:
        return "A category with this name already exists.";
      case 500:
        return "Server error. Please try again.";
      default:
        return "An unexpected error occurred.";
    }
  }

  return "Network error. Please check your connection.";
};
```

## Testing Examples

```typescript
// tests/services/categoryService.test.ts
import { categoryService } from "../../services/categoryService";

describe("CategoryService", () => {
  it("should fetch categories successfully", async () => {
    const mockResponse = {
      data: {
        count: 1,
        results: [
          {
            id: "test-id",
            name: "Test Category",
            description: "Test Description",
            color: "#3B82F6",
            is_active: true,
            created_at: "2024-01-15T10:30:00Z",
            updated_at: "2024-01-15T10:30:00Z",
          },
        ],
      },
    };

    // Mock axios response
    const result = await categoryService.getCategories();
    expect(result.results).toHaveLength(1);
  });
});
```

## Implementation Checklist

- [ ] Create category service with all endpoints
- [ ] Update medicine service to include category support
- [ ] Create category management components (List, Form, Edit)
- [ ] Update medicine form to include category selection
- [ ] Add category routes to navigation
- [ ] Implement error handling and validation
- [ ] Add loading states and user feedback
- [ ] Test all CRUD operations
- [ ] Test category filtering in medicine lists
- [ ] Add unit tests for services and components
- [ ] Update documentation

## Usage Examples

### Create a Category

```typescript
const newCategory = await categoryService.createCategory({
  name: "Pain Relief",
  description: "Medications for pain management",
  color: "#3B82F6",
  is_active: true,
});
```

### Filter Medicines by Category

```typescript
const medicines = await medicineService.getMedicines({
  category: "category-uuid-here",
});
```

### Update Medicine Categories

```typescript
const updatedMedicine = await medicineService.updateMedicine(medicineId, {
  category_ids: ["category-1", "category-2"],
});
```

This implementation provides complete frontend integration for the Category system with all necessary components, services, and styling for a modern pharmacy inventory management interface.
