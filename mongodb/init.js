const databaseName = process.env.MONGO_DB_NAME;
const username = process.env.MONGO_USERNAME;
const password = process.env.MONGO_PASSWORD;

if (!databaseName || !username || !password) {
    throw new Error("Missing MongoDB application configuration.");
}

const applicationDb = db.getSiblingDB(databaseName);

applicationDb.createUser({
    user: username,
    pwd: password,
    roles: [
        {
            role: "readWrite",
            db: databaseName
        }
    ]
});

print("MongoDB application user initialized successfully.");