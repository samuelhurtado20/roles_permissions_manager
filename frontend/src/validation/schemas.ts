import { z } from "zod";

export const loginSchema = z.object({
  email: z.string().email("Por favor, ingresa un email válido"),
  password: z.string().min(8, "La contraseña debe tener al menos 8 caracteres"),
});

export const createUserSchema = z.object({
  email: z.string().email("Por favor, ingresa un email válido"),
  name: z.string().min(1, "El nombre es requerido"),
  password: z.string().min(8, "La contraseña debe tener al menos 8 caracteres"),
  is_active: z.boolean().default(true),
});

export const createRoleSchema = z.object({
  name: z.string().min(1, "El nombre es requerido").max(255),
  description: z.string().max(500).optional(),
  is_active: z.boolean().default(true),
});

export const createPermissionSchema = z.object({
  name: z.string().min(1).max(255),
  description: z.string().max(500).optional(),
  category: z.string().min(1).max(255),
  is_active: z.boolean().default(true),
});

export const createProjectSchema = z.object({
  name: z.string().min(1).max(255),
  description: z.string().max(500).optional(),
});

export const chatQuestionSchema = z.object({
  question: z.string().min(1, "La pregunta es requerida").max(5000),
});

export const promptSchema = z.object({
  prompt: z.string().min(1).max(4000),
});
