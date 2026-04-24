import express from "express";
import { createServer as createViteServer } from "vite";
import path from "path";
import { spawn, ChildProcess, execSync } from "child_process";
import fs from "fs";

async function startServer() {
  const app = express();
  const PORT = 3000;

  let pythonProcess: ChildProcess | null = null;

  function spawnPython() {
    console.log("Initializing AEGIS Swarm Core...");
    
    const localLib = path.join(process.cwd(), "dcgs", "lib");
    if (!fs.existsSync(localLib)) {
      fs.mkdirSync(localLib, { recursive: true });
    }

    console.log("Starting AEGIS Swarm Python Backend...");
    
    // Set PYTHONPATH to include our local lib
    const pythonEnv = { 
      ...process.env, 
      PYTHONPATH: localLib + (process.env.PYTHONPATH ? `:${process.env.PYTHONPATH}` : "")
    };

    pythonProcess = spawn("python3", ["dcgs/main.py"], { env: pythonEnv });

    pythonProcess.stdout?.on("data", (data) => {
      console.log(`[Python] ${data.toString().trim()}`);
    });

    pythonProcess.stderr?.on("data", (data) => {
      console.error(`[Python Error] ${data.toString().trim()}`);
    });

    pythonProcess.on("close", (code) => {
      console.log(`Python process exited with code ${code}. Restarting...`);
      if (code !== 0) setTimeout(spawnPython, 2000);
    });
  }

  // Lifecycle management: Prevent orphaned Python processes
  const cleanup = () => {
    if (pythonProcess) {
      console.log("Terminating AEGIS Swarm backend...");
      pythonProcess.kill("SIGTERM");
    }
    process.exit();
  };

  process.on("SIGTERM", cleanup);
  process.on("SIGINT", cleanup);

  spawnPython();

  app.use(express.json());

  // Proxy API requests to Python (running on 8080)
  app.all("/api/*", async (req, res) => {
    const targetUrl = `http://127.0.0.1:8080${req.url}`;
    try {
      const response = await fetch(targetUrl, {
        method: req.method,
        headers: { "Content-Type": "application/json" },
        body: ["POST", "PUT"].includes(req.method) ? JSON.stringify(req.body) : undefined,
      });
      const data = await response.json();
      res.status(response.status).json(data);
    } catch (error) {
      res.status(500).json({ error: "Communication failure with AEGIS Swarm backend." });
    }
  });

  // Vite stack
  if (process.env.NODE_ENV !== "production") {
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: "spa",
    });
    app.use(vite.middlewares);
  } else {
    const distPath = path.join(process.cwd(), "dist");
    app.use(express.static(distPath));
    app.get("*", (req, res) => {
      res.sendFile(path.join(distPath, "index.html"));
    });
  }

  app.listen(PORT, "0.0.0.0", () => {
    console.log(`C4ISR Command Center online at http://localhost:${PORT}`);
  });
}

startServer();
