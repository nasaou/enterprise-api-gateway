### Learned Skills: Building a Microservices API Gateway

Throughout this project, I gained practical experience with a modern backend architecture by building and managing a complex, containerized system. The key skills I've mastered include:

---

### **1. Containerization & Orchestration**

I learned how to use Docker and Docker Compose to create and manage multi-container applications.

- **Dockerfile Setup**: I defined custom **`Dockerfile`s** to create isolated environments for each microservice. This ensures the application runs consistently, regardless of the deployment environment.
- **`docker-compose.yml` Setup**: I used **`docker-compose.yml`** to define and orchestrate all services in the application (API Gateway, microservices, databases, Redis). This file manages the services, their dependencies, networks, and persistent data volumes, making the entire system easy to start with a single command.

---

### **2. API Development with Flask**

I gained hands-on experience building a robust and professional API using the Flask framework.

- **Defining Routes**: I learned how to define API endpoints using the **`@app.route`** decorator, handling different HTTP methods (`GET`, `POST`, `PUT`, `DELETE`) for a complete RESTful interface.
- **Decorated Functions (`@jwt_required`)**: I created custom function decorators using **`functools.wraps`** to implement cross-cutting concerns like authentication. This modular approach keeps the code clean and separates security logic from the core business logic of each route.
- **API Documentation**: I integrated **Flasgger** to automatically generate an interactive Swagger UI from my code's docstrings. This demonstrates a commitment to professional API standards and makes the API easy for other developers to use.

---

### **3. Database Management with SQLAlchemy**

I used a powerful ORM to interact with a PostgreSQL database, abstracting away raw SQL queries.

- **Defining a Database Schema**: I used **SQLAlchemy** to define database models for `User`, `Product`, and `Order` data. This approach allows Python objects to be seamlessly translated into database tables and rows.
- **Data Manipulation**: I wrote code to perform a full set of **CRUD (Create, Read, Update, Delete)** operations on the database, including fetching, adding, and modifying data.
- **Database Sessions**: I learned to use SQLAlchemy's **`Session`** to manage database transactions. This ensures data integrity and connection efficiency, crucial for production applications.

---

### **4. Advanced Microservices Concepts**

I implemented key architectural patterns that are essential for building complex, scalable systems.

- **Inter-Service Communication**: I built an `order-service` that, upon receiving a new order, makes an internal API call to the `product-service` to check and update inventory. This demonstrates how services collaborate to perform a single business function.
- **Authentication & Authorization (JWT)**: I built a dedicated authentication microservice and implemented **JWT (JSON Web Token)** validation in the API Gateway. This is a standard industry practice for securing microservices and protecting sensitive endpoints.
- **Caching with Redis**: I integrated **Redis** into the API Gateway as a caching layer. This demonstrates an understanding of performance optimization, as the gateway now serves cached responses for frequently accessed `GET` requests, significantly reducing database load and response times.
