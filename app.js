// RATSS University Administration Portal - Production JavaScript

class UniversityAdminSystem {
    constructor() {
        this.apiBase = 'http://localhost:5000/api';
        this.token = localStorage.getItem('authToken');
        this.currentSection = 'dashboard';
        this.currentEntity = null;
        this.currentPage = 1;
        this.searchTerm = '';
        this.searchTimeout = null;
        
        this.initialize();
    }

    initialize() {
        this.setupEventListeners();
        this.checkAuthentication();
    }

    setupEventListeners() {
        // Authentication
        document.getElementById('loginForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.handleLogin();
        });

        document.getElementById('logoutBtn').addEventListener('click', () => {
            this.handleLogout();
        });

        // Navigation
        document.querySelectorAll('.nav-btn, .action-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const section = e.target.closest('button').dataset.section;
                if (section) {
                    this.navigateToSection(section);
                }
            });
        });

        // Search and filters
        document.getElementById('searchInput').addEventListener('input', (e) => {
            this.searchTerm = e.target.value;
            this.debounceSearch();
        });

        document.getElementById('searchBtn').addEventListener('click', () => {
            this.loadEntityData();
        });

        // Pagination
        document.getElementById('prevPage').addEventListener('click', () => {
            if (this.currentPage > 1) {
                this.currentPage--;
                this.loadEntityData();
            }
        });

        document.getElementById('nextPage').addEventListener('click', () => {
            this.currentPage++;
            this.loadEntityData();
        });

        // CRUD operations
        document.getElementById('addBtn').addEventListener('click', () => {
            this.showCreateModal();
        });

        document.getElementById('exportBtn').addEventListener('click', () => {
            this.exportEntityData();
        });

        document.getElementById('refreshBtn').addEventListener('click', () => {
            this.loadEntityData();
        });

        // Admin tools
        document.getElementById('vacuumBtn').addEventListener('click', () => {
            this.performDatabaseMaintenance();
        });

        document.getElementById('backupBtn').addEventListener('click', () => {
            this.downloadDatabaseBackup();
        });

        // Modal controls
        document.getElementById('closeModal').addEventListener('click', () => {
            this.hideModal();
        });

        document.getElementById('cancelBtn').addEventListener('click', () => {
            this.hideModal();
        });

        document.getElementById('saveBtn').addEventListener('click', () => {
            this.saveEntityRecord();
        });

        // Modal backdrop click
        document.querySelector('.modal-backdrop').addEventListener('click', () => {
            this.hideModal();
        });
    }

    checkAuthentication() {
        if (this.token && this.isValidToken()) {
            this.showMainApplication();
            this.loadDashboardData();
        } else {
            this.showLoginScreen();
        }
    }

    isValidToken() {
        try {
            const payload = JSON.parse(atob(this.token.split('.')[1]));
            return payload.exp * 1000 > Date.now();
        } catch (error) {
            return false;
        }
    }

    async handleLogin() {
        const username = document.getElementById('username').value.trim();
        const password = document.getElementById('password').value;
        const errorElement = document.getElementById('loginError');

        if (!username || !password) {
            this.showError('Please enter both username and password', errorElement);
            return;
        }

        try {
            const response = await this.makeApiRequest('/auth/login', {
                method: 'POST',
                body: JSON.stringify({ username, password })
            });

            if (response.ok) {
                const data = await response.json();
                this.token = data.token;
                localStorage.setItem('authToken', data.token);
                localStorage.setItem('username', data.username);
                
                document.getElementById('userWelcome').textContent = `Welcome, ${data.username}`;
                this.showMainApplication();
                this.loadDashboardData();
                this.hideError(errorElement);
            } else {
                const errorData = await response.json();
                this.showError(errorData.error || 'Authentication failed', errorElement);
            }
        } catch (error) {
            this.showError('Network error. Please check your connection.', errorElement);
        }
    }

    handleLogout() {
        this.token = null;
        localStorage.removeItem('authToken');
        localStorage.removeItem('username');
        this.showLoginScreen();
    }

    showLoginScreen() {
        document.getElementById('loginScreen').classList.remove('hidden');
        document.getElementById('app').classList.add('hidden');
        document.getElementById('username').value = '';
        document.getElementById('password').value = '';
    }

    showMainApplication() {
        document.getElementById('loginScreen').classList.add('hidden');
        document.getElementById('app').classList.remove('hidden');
        
        const username = localStorage.getItem('username');
        if (username) {
            document.getElementById('userWelcome').textContent = `Welcome, ${username}`;
        }
    }

    navigateToSection(section) {
        // Update navigation state
        document.querySelectorAll('.nav-btn').forEach(btn => {
            btn.classList.remove('active');
        });
        
        const activeBtn = document.querySelector(`[data-section="${section}"]`);
        if (activeBtn) {
            activeBtn.classList.add('active');
        }

        // Hide all sections
        document.querySelectorAll('.content-section').forEach(sec => {
            sec.classList.remove('active');
        });

        this.currentSection = section;
        this.currentPage = 1;
        this.searchTerm = '';
        document.getElementById('searchInput').value = '';

        if (section === 'dashboard') {
            document.getElementById('dashboard').classList.add('active');
            this.loadDashboardData();
        } else if (section === 'admin') {
            document.getElementById('admin').classList.add('active');
        } else {
            document.getElementById('dataTableSection').classList.add('active');
            this.currentEntity = section;
            this.setupDataSection(section);
            this.loadEntityData();
        }
    }

    async loadDashboardData() {
        try {
            const response = await this.makeApiRequest('/dashboard/stats');
            
            if (response.ok) {
                const stats = await response.json();
                this.updateDashboardStats(stats);
            }
        } catch (error) {
            console.error('Failed to load dashboard data:', error);
        }
    }

    updateDashboardStats(stats) {
        const statElements = {
            'totalStudents': stats.total_students || 0,
            'totalProfessors': stats.total_professors || 0,
            'totalCourses': stats.total_courses || 0,
            'totalStaff': stats.total_staff || 0,
            'totalClubs': stats.total_clubs || 0,
            'activeResearch': stats.active_research || 0,
            'upcomingEvents': stats.upcoming_events || 0,
            'activeSchedules': stats.active_schedules || 0
        };

        Object.entries(statElements).forEach(([elementId, value]) => {
            const element = document.getElementById(elementId);
            if (element) {
                element.textContent = value.toLocaleString();
            }
        });
    }

    setupDataSection(entity) {
        const entityTitles = {
            colleges: 'Colleges',
            departments: 'Departments',
            professors: 'Professors',
            students: 'Students',
            courses: 'Courses',
            staff: 'Staff',
            classrooms: 'Classrooms',
            schedules: 'Course Schedules',
            enrollments: 'Enrollments',
            fees: 'Tuition & Fees',
            accounts: 'Student Accounts',
            payments: 'Fee Payments',
            libraries: 'Libraries',
            books: 'Books',
            clubs: 'Clubs',
            events: 'Events',
            sports: 'Sports',
            research: 'Research Projects',
            publications: 'Publications',
            alumni: 'Alumni'
        };

        const title = entityTitles[entity] || this.capitalizeFirst(entity);
        document.getElementById('sectionTitle').textContent = title;
        document.getElementById('searchInput').placeholder = `Search ${title.toLowerCase()}...`;
    }

    async loadEntityData() {
        if (!this.currentEntity) return;

        const loadingSpinner = document.getElementById('loadingSpinner');
        const dataTable = document.getElementById('dataTable');
        
        loadingSpinner.classList.remove('hidden');
        dataTable.style.opacity = '0.5';

        try {
            const params = new URLSearchParams({
                page: this.currentPage,
                per_page: 20,
                search: this.searchTerm
            });

            const response = await this.makeApiRequest(`/${this.currentEntity}?${params}`);

            if (response.ok) {
                const data = await response.json();
                this.renderDataTable(data.data);
                this.updatePaginationInfo(data.page, data.total_pages, data.total);
            } else {
                this.showToast('Failed to load data', 'error');
            }
        } catch (error) {
            console.error('Failed to load entity data:', error);
            this.showToast('Network error occurred', 'error');
        } finally {
            loadingSpinner.classList.add('hidden');
            dataTable.style.opacity = '1';
        }
    }

    renderDataTable(data) {
        const tableHeader = document.getElementById('tableHeader');
        const tableBody = document.getElementById('tableBody');

        tableHeader.innerHTML = '';
        tableBody.innerHTML = '';

        if (!data || data.length === 0) {
            tableBody.innerHTML = '<tr><td colspan="100%" class="text-center">No data available</td></tr>';
            return;
        }

        // Create headers
        const headers = Object.keys(data[0]).filter(key => 
            !key.toLowerCase().includes('password') && 
            !key.toLowerCase().includes('hash')
        );
        
        headers.forEach(header => {
            const th = document.createElement('th');
            th.textContent = this.formatColumnHeader(header);
            tableHeader.appendChild(th);
        });

        // Add actions header
        const actionsHeader = document.createElement('th');
        actionsHeader.textContent = 'Actions';
        actionsHeader.style.width = '120px';
        tableHeader.appendChild(actionsHeader);

        // Create rows
        data.forEach(item => {
            const row = document.createElement('tr');
            
            headers.forEach(header => {
                const td = document.createElement('td');
                const value = item[header];
                td.textContent = value !== null && value !== undefined ? value : '-';
                row.appendChild(td);
            });

            // Add action buttons
            const actionsTd = document.createElement('td');
            const itemId = this.getItemId(item);
            actionsTd.innerHTML = `
                <div style="display: flex; gap: 0.25rem;">
                    <button class="btn btn-outline" onclick="adminSystem.viewRecord(${this.escapeHtml(JSON.stringify(item))})" title="View">View</button>
                    <button class="btn btn-outline" onclick="adminSystem.editRecord(${this.escapeHtml(JSON.stringify(item))})" title="Edit">Edit</button>
                    <button class="btn btn-outline" onclick="adminSystem.deleteRecord(${itemId})" title="Delete">Delete</button>
                </div>
            `;
            row.appendChild(actionsTd);
            
            tableBody.appendChild(row);
        });
    }

    formatColumnHeader(header) {
        return header
            .replace(/([A-Z])/g, ' $1')
            .replace(/^./, str => str.toUpperCase())
            .replace(/_/g, ' ')
            .trim();
    }

    getItemId(item) {
        const idFields = Object.keys(item).filter(key => 
            key.toLowerCase().includes('id') && 
            typeof item[key] === 'number'
        );
        return item[idFields[0]] || item.id || 0;
    }

    updatePaginationInfo(currentPage, totalPages, totalItems) {
        document.getElementById('pageInfo').textContent = 
            `Page ${currentPage} of ${totalPages} (${totalItems} total)`;
        
        document.getElementById('prevPage').disabled = currentPage <= 1;
        document.getElementById('nextPage').disabled = currentPage >= totalPages;
    }

    debounceSearch() {
        clearTimeout(this.searchTimeout);
        this.searchTimeout = setTimeout(() => {
            this.currentPage = 1;
            this.loadEntityData();
        }, 500);
    }

    showCreateModal() {
        document.getElementById('modalTitle').textContent = `Add New ${this.capitalizeFirst(this.currentEntity.slice(0, -1))}`;
        this.generateEntityForm();
        document.getElementById('modal').classList.remove('hidden');
    }

    editRecord(record) {
        document.getElementById('modalTitle').textContent = `Edit ${this.capitalizeFirst(this.currentEntity.slice(0, -1))}`;
        this.generateEntityForm(record);
        document.getElementById('modal').classList.remove('hidden');
    }

    viewRecord(record) {
        const formattedRecord = Object.entries(record)
            .map(([key, value]) => `${this.formatColumnHeader(key)}: ${value || 'N/A'}`)
            .join('\n');
        
        alert(`Record Details:\n\n${formattedRecord}`);
    }

    async deleteRecord(id) {
        if (!confirm('Are you sure you want to delete this record? This action cannot be undone.')) {
            return;
        }

        try {
            const response = await this.makeApiRequest(`/${this.currentEntity}/${id}`, {
                method: 'DELETE'
            });

            if (response.ok) {
                this.showToast('Record deleted successfully');
                this.loadEntityData();
            } else {
                const errorData = await response.json();
                this.showToast(errorData.error || 'Failed to delete record', 'error');
            }
        } catch (error) {
            this.showToast('Network error occurred', 'error');
        }
    }

    generateEntityForm(data = null) {
        const form = document.getElementById('modalForm');
        form.innerHTML = '';

        const fields = this.getEntityFormFields(this.currentEntity);
        
        fields.forEach(field => {
            const formGroup = document.createElement('div');
            formGroup.className = 'form-group';

            const label = document.createElement('label');
            label.textContent = this.formatColumnHeader(field.name);
            label.setAttribute('for', field.name);

            let input;
            if (field.type === 'textarea') {
                input = document.createElement('textarea');
                input.rows = 3;
            } else if (field.type === 'select' && field.options) {
                input = document.createElement('select');
                field.options.forEach(option => {
                    const optionElement = document.createElement('option');
                    optionElement.value = option.value;
                    optionElement.textContent = option.text;
                    input.appendChild(optionElement);
                });
            } else {
                input = document.createElement('input');
                input.type = field.type || 'text';
            }

            input.id = field.name;
            input.name = field.name;
            input.required = field.required || false;

            if (data && data[field.name] !== undefined) {
                input.value = data[field.name];
            }

            formGroup.appendChild(label);
            formGroup.appendChild(input);
            form.appendChild(formGroup);
        });
    }

    getEntityFormFields(entity) {
        const fieldMappings = {
            students: [
                { name: 'FirstName', type: 'text', required: true },
                { name: 'LastName', type: 'text', required: true },
                { name: 'Email', type: 'email', required: true },
                { name: 'PhoneNumber', type: 'tel' },
                { name: 'DateOfBirth', type: 'date' },
                { name: 'Gender', type: 'select', options: [
                    { value: '', text: 'Select Gender' },
                    { value: 'Male', text: 'Male' },
                    { value: 'Female', text: 'Female' },
                    { value: 'Other', text: 'Other' }
                ]},
                { name: 'Address', type: 'textarea' },
                { name: 'EnrollmentStatus', type: 'select', options: [
                    { value: 'Active', text: 'Active' },
                    { value: 'Inactive', text: 'Inactive' },
                    { value: 'Graduated', text: 'Graduated' }
                ]}
            ],
            professors: [
                { name: 'FirstName', type: 'text', required: true },
                { name: 'LastName', type: 'text', required: true },
                { name: 'Email', type: 'email', required: true },
                { name: 'PhoneNumber', type: 'tel', required: true },
                { name: 'OfficeLocation', type: 'text' },
                { name: 'Salary', type: 'number' }
            ],
            courses: [
                { name: 'CourseCode', type: 'text', required: true },
                { name: 'CourseName', type: 'text', required: true },
                { name: 'Credits', type: 'number', required: true },
                { name: 'Description', type: 'textarea' }
            ],
            colleges: [
                { name: 'CollegeName', type: 'text', required: true },
                { name: 'EstablishedYear', type: 'number' },
                { name: 'Description', type: 'textarea' }
            ],
            departments: [
                { name: 'DepartmentName', type: 'text', required: true },
                { name: 'EstablishedYear', type: 'number' },
                { name: 'Description', type: 'textarea' }
            ]
        };

        return fieldMappings[entity] || [
            { name: 'Name', type: 'text', required: true },
            { name: 'Description', type: 'textarea' }
        ];
    }

    async saveEntityRecord() {
        const form = document.getElementById('modalForm');
        const formData = new FormData(form);
        const data = Object.fromEntries(formData.entries());

        // Remove empty fields
        Object.keys(data).forEach(key => {
            if (data[key] === '') {
                delete data[key];
            }
        });

        try {
            const response = await this.makeApiRequest(`/${this.currentEntity}`, {
                method: 'POST',
                body: JSON.stringify(data)
            });

            if (response.ok) {
                this.showToast('Record saved successfully');
                this.hideModal();
                this.loadEntityData();
            } else {
                const errorData = await response.json();
                this.showToast(errorData.error || 'Failed to save record', 'error');
            }
        } catch (error) {
            this.showToast('Network error occurred', 'error');
        }
    }

    hideModal() {
        document.getElementById('modal').classList.add('hidden');
    }

    async exportEntityData() {
        try {
            const response = await this.makeApiRequest(`/export/${this.currentEntity}`);

            if (response.ok) {
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `${this.currentEntity}_export.csv`;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                window.URL.revokeObjectURL(url);
                
                this.showToast('Data exported successfully');
            } else {
                this.showToast('Export failed', 'error');
            }
        } catch (error) {
            this.showToast('Network error occurred', 'error');
        }
    }

    async performDatabaseMaintenance() {
        if (!confirm('This will optimize the database performance. Continue?')) {
            return;
        }

        try {
            const response = await this.makeApiRequest('/admin/vacuum', {
                method: 'POST'
            });

            if (response.ok) {
                this.showToast('Database optimization completed successfully');
            } else {
                this.showToast('Database optimization failed', 'error');
            }
        } catch (error) {
            this.showToast('Network error occurred', 'error');
        }
    }

    async downloadDatabaseBackup() {
        try {
            const response = await this.makeApiRequest('/admin/backup');

            if (response.ok) {
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `RATSS_backup_${new Date().toISOString().split('T')[0]}.db`;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                window.URL.revokeObjectURL(url);
                
                this.showToast('Database backup downloaded successfully');
            } else {
                this.showToast('Backup failed', 'error');
            }
        } catch (error) {
            this.showToast('Network error occurred', 'error');
        }
    }

    async makeApiRequest(endpoint, options = {}) {
        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json',
                ...(this.token && { 'Authorization': `Bearer ${this.token}` })
            }
        };

        const mergedOptions = {
            ...defaultOptions,
            ...options,
            headers: {
                ...defaultOptions.headers,
                ...options.headers
            }
        };

        return fetch(`${this.apiBase}${endpoint}`, mergedOptions);
    }

    showToast(message, type = 'success') {
        const toast = document.getElementById('toast');
        toast.textContent = message;
        toast.className = `toast ${type}`;
        toast.classList.remove('hidden');

        setTimeout(() => {
            toast.classList.add('hidden');
        }, 4000);
    }

    showError(message, element) {
        element.textContent = message;
        element.classList.remove('hidden');
    }

    hideError(element) {
        element.classList.add('hidden');
    }

    capitalizeFirst(str) {
        return str.charAt(0).toUpperCase() + str.slice(1);
    }

    escapeHtml(unsafe) {
        return unsafe
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }
}

// Initialize the application
const adminSystem = new UniversityAdminSystem();
